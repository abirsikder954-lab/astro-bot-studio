import os, json, sqlite3, secrets, hashlib, hmac, time
from pathlib import Path
from typing import Optional
import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB = DATA_DIR / "studio.sqlite3"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ENC_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
SECRET = os.getenv("STUDIO_SECRET", "")
if not ADMIN_PASSWORD or not ENC_KEY or not SECRET:
    # Safe local preview defaults only. Configure environment variables before public deployment.
    ADMIN_PASSWORD = ADMIN_PASSWORD or "change-me-now"
    ENC_KEY = ENC_KEY or Fernet.generate_key().decode()
    SECRET = SECRET or secrets.token_urlsafe(48)
fernet = Fernet(ENC_KEY.encode())
signer = URLSafeTimedSerializer(SECRET, salt="astro-studio-session")
app = FastAPI(title="ASTRO BOT STUDIO", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS bots(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            username TEXT, token TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS configs(
            bot_id INTEGER PRIMARY KEY, welcome TEXT DEFAULT '',
            buttons TEXT DEFAULT '[]', theme TEXT DEFAULT 'violet',
            premium_emoji_id TEXT DEFAULT '', updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(bot_id) REFERENCES bots(id) ON DELETE CASCADE)""")
init_db()

def session_user(request: Request):
    cookie = request.cookies.get("astro_session")
    if not cookie: return False
    try:
        data = signer.loads(cookie, max_age=60*60*12)
        return data.get("admin") is True
    except (BadSignature, SignatureExpired):
        return False

def require_admin(request: Request):
    if not session_user(request):
        raise HTTPException(401, "Please sign in first")

def bot_token(row):
    return fernet.decrypt(row["token"].encode()).decode()

def layout(request, page, **kwargs):
    return templates.TemplateResponse(page, {"request": request, "logged_in": session_user(request), **kwargs})

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not session_user(request): return layout(request, "login.html", error=None)
    with db() as con:
        bots = con.execute("SELECT id,name,username,created_at FROM bots ORDER BY id DESC").fetchall()
    return layout(request, "dashboard.html", bots=bots)

@app.post("/login")
def login(request: Request, password: str = Form(...)):
    if not hmac.compare_digest(hashlib.sha256(password.encode()).digest(), hashlib.sha256(ADMIN_PASSWORD.encode()).digest()):
        return layout(request, "login.html", error="Password does not match.")
    response = RedirectResponse("/", status_code=303)
    response.set_cookie("astro_session", signer.dumps({"admin": True}), httponly=True, secure=True, samesite="lax", max_age=43200)
    return response

@app.post("/logout")
def logout():
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("astro_session")
    return response

@app.post("/bots/connect")
async def connect_bot(request: Request, token: str = Form(...)):
    require_admin(request)
    token = token.strip()
    if len(token) < 30 or ":" not in token:
        return RedirectResponse("/?notice=Invalid+token+format", status_code=303)
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            result = (await client.get(f"https://api.telegram.org/bot{token}/getMe")).json()
        if not result.get("ok"):
            return RedirectResponse("/?notice=Telegram+could+not+verify+this+token", status_code=303)
        info = result["result"]
    except Exception:
        return RedirectResponse("/?notice=Telegram+verification+failed", status_code=303)
    with db() as con:
        cur = con.execute("INSERT INTO bots(name,username,token) VALUES(?,?,?)",
            (info.get("first_name","Telegram bot"), info.get("username",""), fernet.encrypt(token.encode()).decode()))
        con.execute("INSERT INTO configs(bot_id) VALUES(?)", (cur.lastrowid,))
    return RedirectResponse(f"/bot/{cur.lastrowid}?notice=Bot+connected", status_code=303)

@app.get("/bot/{bot_id}", response_class=HTMLResponse)
def edit_bot(request: Request, bot_id: int):
    require_admin(request)
    with db() as con:
        bot = con.execute("SELECT id,name,username,created_at FROM bots WHERE id=?", (bot_id,)).fetchone()
        cfg = con.execute("SELECT * FROM configs WHERE bot_id=?", (bot_id,)).fetchone()
    if not bot: raise HTTPException(404, "Bot not found")
    return layout(request, "editor.html", bot=bot, cfg=cfg, buttons=json.loads(cfg["buttons"] or "[]"))

@app.post("/bot/{bot_id}/save")
def save_config(request: Request, bot_id: int, welcome: str = Form(""),
                buttons_json: str = Form("[]"), theme: str = Form("violet"),
                premium_emoji_id: str = Form("")):
    require_admin(request)
    if len(welcome) > 4000: raise HTTPException(400, "Welcome message is too long")
    try:
        buttons = json.loads(buttons_json)
        if not isinstance(buttons, list) or len(buttons) > 24: raise ValueError()
        clean = []
        for b in buttons:
            label = str(b.get("label","")).strip()[:48]
            if label: clean.append({"label":label, "url":str(b.get("url","")).strip()[:500]})
    except Exception:
        raise HTTPException(400, "Invalid button configuration")
    with db() as con:
        exists = con.execute("SELECT id FROM bots WHERE id=?", (bot_id,)).fetchone()
        if not exists: raise HTTPException(404, "Bot not found")
        con.execute("""UPDATE configs SET welcome=?,buttons=?,theme=?,premium_emoji_id=?,updated_at=CURRENT_TIMESTAMP
                       WHERE bot_id=?""", (welcome, json.dumps(clean), theme, premium_emoji_id[:128], bot_id))
    return RedirectResponse(f"/bot/{bot_id}?notice=Configuration+saved", status_code=303)

@app.get("/bot/{bot_id}/export")
def export_config(request: Request, bot_id: int):
    require_admin(request)
    with db() as con:
        bot = con.execute("SELECT name,username FROM bots WHERE id=?", (bot_id,)).fetchone()
        cfg = con.execute("SELECT welcome,buttons,theme,premium_emoji_id,updated_at FROM configs WHERE bot_id=?", (bot_id,)).fetchone()
    if not bot: raise HTTPException(404, "Bot not found")
    payload = {"bot":dict(bot), "welcome":cfg["welcome"], "buttons":json.loads(cfg["buttons"]),
               "theme":cfg["theme"], "premium_emoji_id":cfg["premium_emoji_id"],
               "updated_at":cfg["updated_at"], "note":"Apply this configuration from your bot's own backend. Telegram keyboard buttons do not support custom CSS colors."}
    return JSONResponse(payload, headers={"Content-Disposition":f'attachment; filename="astro-bot-{bot_id}-config.json"'})

@app.post("/bot/{bot_id}/delete")
def delete_bot(request: Request, bot_id: int):
    require_admin(request)
    with db() as con:
        con.execute("DELETE FROM configs WHERE bot_id=?", (bot_id,))
        con.execute("DELETE FROM bots WHERE id=?", (bot_id,))
    return RedirectResponse("/", status_code=303)

@app.get("/health")
def health():
    return {"status":"ok","service":"ASTRO BOT STUDIO"}

@app.get("/api/bot/{bot_id}/config")
def api_config(request: Request, bot_id: int):
    require_admin(request)
    with db() as con:
        cfg = con.execute("SELECT welcome,buttons,theme,premium_emoji_id FROM configs WHERE bot_id=?", (bot_id,)).fetchone()
    if not cfg: raise HTTPException(404, "Configuration not found")
    return {"welcome":cfg["welcome"], "buttons":json.loads(cfg["buttons"]),
            "theme":cfg["theme"], "premium_emoji_id":cfg["premium_emoji_id"]}
