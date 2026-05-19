# Discord Moderation Bot

Full-featured moderation bot with slash commands. Auto-mod, warnings system, kick, ban, mute, purge, and action logging.

---

## Features

- Slash commands (warn, kick, ban, mute, unmute, purge)
- Warning system with persistence
- Auto-mod (banned word filter)
- Action logging to a designated channel
- Member join/leave tracking
- Configurable via config.json

---

## Requirements

- Python 3.8+
- discord.py 2.x

---

## Setup

1. Create a bot at https://discord.com/developers/applications
2. Enable Message Content Intent and Server Members Intent
3. Invite bot with permissions: Manage Messages, Kick, Ban, Moderate Members

```bash
git clone https://github.com/ratelimitv1/discord-modbot.git
cd discord-modbot
pip install -r requirements.txt
python main.py
```

---

## License

MIT
