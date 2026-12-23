# Telegram UI capability notes

The Telegram Bot API allows bots to send messages, reply keyboards, inline keyboards, callback data, URL buttons, and supported message entities. It does not provide arbitrary CSS for native keyboard buttons.

A website can offer its own styled controls and preview, but that styling remains on the website. A Telegram client renders native buttons according to Telegram's interface.

The custom emoji entity is attached to supported message text/caption entities with the required offsets and entity type. An emoji ID is not a general button-background or button-icon styling property. Confirm the current Bot API requirements before using a particular entity.

ASTRO BOT STUDIO stores a configuration and exports it. It cannot inspect or rewrite the source code of a bot merely because a token is supplied. The bot's own backend must integrate with the configuration.
