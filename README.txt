EASY VAPE BATTLE — Telegram bot starter

1) Create a private repository or upload these files to your VPS.
2) Install Docker, or use Python 3.12+.
3) Set environment variables:
   BOT_TOKEN = token from BotFather (keep secret)
   ADMIN_IDS = comma-separated Telegram numeric IDs of you and management
4) Run:
   docker build -t easy-vape-battle .
   docker run -d --restart unless-stopped --name easy-vape-battle \
     -e BOT_TOKEN='YOUR_TOKEN' -e ADMIN_IDS='YOUR_ID,MANAGER_ID' \
     -v $(pwd)/data:/app/data -e DB_PATH=/app/data/battle.sqlite3 \
     easy-vape-battle

For local Python run:
   pip install -r requirements.txt
   export BOT_TOKEN='YOUR_TOKEN'
   export ADMIN_IDS='YOUR_ID,MANAGER_ID'
   python bot.py

Get a numeric Telegram ID by messaging the bot /adminid.
Add the IDs to ADMIN_IDS and restart the bot.

Commands:
 /start — register / open menu
 /adminid — show your Telegram numeric ID
 /admin — admin help
 /award ID POINTS REASON — manual points
 /stats — statistics

Important:
- Never post your bot token in chats or screenshots.
- If a token is exposed, revoke it with BotFather and replace it.
- This starter quiz covers safe workplace conduct, customer service and compliance.
- It does not contain product-use or nicotine-sales instructions.
- Before a company-wide launch, confirm local legal requirements and internal policies.
