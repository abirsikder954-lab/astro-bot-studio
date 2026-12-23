# Deployment checklist

- [ ] Upload all files, not only `main.py`.
- [ ] Use Python 3.10 or newer.
- [ ] Set a strong `ADMIN_PASSWORD`.
- [ ] Generate a valid Fernet `TOKEN_ENCRYPTION_KEY`.
- [ ] Set a long random `STUDIO_SECRET`.
- [ ] Attach persistent disk at `/var/data`.
- [ ] Set `DATA_DIR=/var/data`.
- [ ] Use HTTPS.
- [ ] Test `/health`.
- [ ] Sign in and connect a test bot.
- [ ] Export configuration and verify the JSON.
- [ ] Never expose the token in screenshots or logs.
