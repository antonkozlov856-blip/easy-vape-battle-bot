EASY VAPE BATTLE — Render Web Service package

This starter is limited to general workplace conduct, customer service,
age-check compliance, privacy, and team coordination. It intentionally
does not include instructions for using, consuming, recommending, or selling
nicotine/tobacco products.

1) Upload these files to the GitHub repository root.
2) In Render, create a Python 3 Web Service connected to this repository.
3) Build Command: pip install -r requirements.txt
4) Start Command: python bot.py
5) Add environment variables in Render:
   BOT_TOKEN = token from BotFather (keep secret)
   ADMIN_IDS = comma-separated Telegram numeric IDs of authorized admins
   RENDER_EXTERNAL_URL = https://YOUR-SERVICE-NAME.onrender.com
   WEBHOOK_PATH = a long random path containing only letters, numbers, _ or -
   WEBHOOK_SECRET = a random secret token (letters, numbers, _ or -)
   PORT = 10000 (Render normally supplies PORT automatically)

Important hosting limitations:
- Render free web services can spin down when idle; this is not guaranteed 24/7.
- The local SQLite database on a free instance may be lost when the service
  restarts or is redeployed. Do not use this setup for permanent scoring until
  an external persistent database is connected.
- Never share BOT_TOKEN or WEBHOOK_SECRET in screenshots or chats.
- If BOT_TOKEN is exposed, revoke it with BotFather and replace it.
- Add admin Telegram IDs using /adminid, then place them in ADMIN_IDS and redeploy.

Commands:
 /start — register / open menu
 /adminid — show your Telegram numeric ID
 /admin — admin help
 /award ID POINTS REASON — personal points (admins only)
 /teamaward STORE_NAME POINTS REASON — team points (admins only)
 /teams — store leaderboard
 /stats — statistics (admins only)
