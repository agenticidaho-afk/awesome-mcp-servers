# Run the CRM in the cloud (always on, no Cursor needed)

Deploy the CRM so you can open **Chat** and **Dashboard** from any device, any time. The server runs in the cloud; you don't need your laptop or Cursor running.

---

## What gets deployed

- **CRM HTTP server** (Python): Chat UI, Dashboard, POST /lead, GET /trends, GET /recommendations.
- **SQLite** for leads (stored in a volume or persistent disk so data survives restarts).
- Optional: set **OPENAI_API_KEY** or **OPENROUTER_API_KEY** so the chat AI works.

---

## Option 1: Railway (simple, free tier)

1. **Sign up:** [railway.app](https://railway.app) (GitHub login).

2. **New project → Deploy from GitHub:**  
   Connect your repo (or push the Deep dive agent repo to GitHub first).

3. **Root directory:** Set to **`crm-bridge`** (so Railway uses the Dockerfile there, or use Nixpacks and set start command).

4. **Or use Docker:**  
   - In Railway: New → Empty project → Add **Dockerfile** (use the one in `crm-bridge/Dockerfile`).  
   - Set **Root Directory** to `crm-bridge` so the build context is correct.

5. **Variables** (Railway dashboard → Variables):
   - `CRM_HTTP_API_KEY` = a long random secret (e.g. from `openssl rand -hex 32`).
   - `CRM_HTTP_REQUIRE_AUTH` = `1` (so only requests with the key can use the API and chat).
   - `OPENAI_API_KEY` or `OPENROUTER_API_KEY` = your key (so chat AI works).

6. **Persistent storage (so leads aren’t lost):**  
   Railway → your service → **Volumes** → Add volume, mount path **`/data`**.  
   The app uses `CRM_BRIDGE_DB=/data/lead_responses.db`, so the DB will be on the volume.

7. **Deploy.** Railway assigns a URL like `https://your-app.up.railway.app`. Open **`https://your-app.up.railway.app/chat`** in the browser.

8. **Use the API / Chat from elsewhere:**  
   Send the API key in the header:  
   `Authorization: Bearer YOUR_CRM_HTTP_API_KEY` or `X-API-Key: YOUR_CRM_HTTP_API_KEY`.

---

## Option 2: Render (free tier, no Docker required)

1. **Sign up:** [render.com](https://render.com).

2. **New → Web Service.** Connect your GitHub repo.

3. **Settings:**
   - **Root Directory:** `crm-bridge`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python src/crm_http.py`

4. **Environment:**
   - `CRM_HTTP_API_KEY` = your secret key
   - `CRM_HTTP_REQUIRE_AUTH` = `1`
   - `OPENAI_API_KEY` or `OPENROUTER_API_KEY` = your key

5. **Persistent disk (optional):**  
   Render → your service → **Disk** → Add disk, mount **`/data`**.  
   Add env: **`CRM_BRIDGE_DB`** = **`/data/lead_responses.db`**.

6. **Deploy.** Open **`https://your-service.onrender.com/chat`**.

---

## Option 3: Any VPS (DigitalOcean, Linode, etc.)

1. **Server:** Create an Ubuntu (or similar) VM.

2. **On the server:**
   ```bash
   sudo apt update && sudo apt install -y python3 python3-pip
   git clone <your-repo-url> app && cd app/crm-bridge
   pip3 install -r requirements.txt
   ```

3. **Run with a process manager (so it restarts and survives logout):**
   ```bash
   # Example with systemd
   sudo nano /etc/systemd/system/crm-http.service
   ```
   Contents:
   ```ini
   [Unit]
   Description=CRM HTTP
   After=network.target

   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/home/ubuntu/app/crm-bridge/src
   Environment="CRM_BRIDGE_DB=/home/ubuntu/app/data/lead_responses.db"
   Environment="CRM_HTTP_API_KEY=your-secret"
   Environment="CRM_HTTP_REQUIRE_AUTH=1"
   ExecStart=/usr/bin/python3 crm_http.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   Then:
   ```bash
   mkdir -p /home/ubuntu/app/data
   sudo systemctl enable crm-http && sudo systemctl start crm-http
   ```

4. **Put Nginx (or Caddy) in front** with HTTPS and proxy to `http://127.0.0.1:8765` (or whatever port the app uses). Set **PORT=8765** if you don’t set PORT in the environment.

---

## Environment variables (all options)

| Variable | Required | Description |
|----------|----------|-------------|
| `PORT` | No | Port to listen on (Railway/Render set this automatically). |
| `CRM_HTTP_PORT` | No | Used if `PORT` is not set (default 8765). |
| `CRM_HTTP_API_KEY` | **Yes (in production)** | Secret key; send as `Authorization: Bearer <key>` or `X-API-Key: <key>`. |
| `CRM_HTTP_REQUIRE_AUTH` | No | Set to `1` so unauthenticated requests get 401. |
| `OPENAI_API_KEY` or `OPENROUTER_API_KEY` | No | For chat AI; without it, chat still loads but won’t call an LLM. |
| `CRM_BRIDGE_DB` | No | Path to SQLite file (default: `lead_responses.db` in app dir). Use `/data/lead_responses.db` with a volume for persistence. |

---

## After deploy

- **Chat:** `https://your-app-url/chat`
- **Dashboard:** `https://your-app-url/dashboard`
- **Health (no auth):** `https://your-app-url/health`

In the browser you’ll need to log in or send the API key only if you set **CRM_HTTP_REQUIRE_AUTH=1**; the chat UI can send the key in a header if you add a small login step, or you can keep auth off for a private/internal URL and protect access with a VPN or firewall instead.

---

## Security reminder

- Always set **CRM_HTTP_API_KEY** and **CRM_HTTP_REQUIRE_AUTH=1** when the URL is reachable from the internet.
- Don’t commit API keys; use the platform’s **secrets / environment** UI.
- See [SECURITY.md](../SECURITY.md) for the full checklist.
