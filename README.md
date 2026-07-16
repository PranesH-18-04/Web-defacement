# DefaceGuard: Website Defacement Detection & Vulnerability Assessment Platform

DefaceGuard is a multi-tenant, secure cybersecurity monitoring platform that continuously protects web assets. It tracks visual layout changes, DOM structural deviations, content/keyword injections, and reports critical vulnerability indices (SSL/TLS issues, open ports, missing HTTP security headers). The platform integrates a Virtual Security Analyst AI agent (BYOK) to rank threat levels and provide step-by-step developer remediation code patches.

---

## Architecture & Modules Overview

1. **Multi-Tenant Dashboard:** Centrally aggregates metrics (Healthy, Defaced, Vulnerable, Warning).
2. **Defacement diff engine:** Employs headless Playwright Chromium sessions to capture visual states, and performs grayscale similarity comparison checks against baselines (Pillow).
3. **Vulnerability Auditor:** Runs socket checks for common open ports, parses HTTP headers for security posture (CSP, HSTS, X-Frame-Options), checks SSL validity certificates, and detects exposed technology banners.
4. **AI virtual analyst (BYOK):** Interacts with Gemini, OpenAI, or Anthropic LLM API keys configured via environment variables to draft remediation guides.
5. **Tamper-Evident Audit Ledger:** Cryptographically logs database actions into a SHA-256 hash chain where each log incorporates the hash of the preceding entry.
6. **Real-time Alerting:** Sends email digests (SMTP/Resend) and posts embeddings to Slack or Discord webhook channels.

---

## Directory Structure

```text
deface-guard/
├── backend/
│   ├── app/
│   │   ├── utils/
│   │   │   ├── ai.py           # BYOK LLM Analyst
│   │   │   ├── alerts.py       # SMTP, Slack & Discord Webhooks
│   │   │   ├── audit.py        # Cryptographic Audit Log Chains
│   │   │   ├── defacement.py   # Playwright Snapshot & Grayscale Pixel Diff
│   │   │   ├── scanner.py      # Active SSL, Header & Port Auditors
│   │   │   └── workflow.py     # Unified Orchestration Scan Workflow
│   │   ├── tests/
│   │   │   ├── test_audit.py   # Chaining & Tamper Verification tests
│   │   │   └── test_scanners.py# Vulnerability check logic tests
│   │   ├── templates/
│   │   │   └── dashboard.html  # FastAPI SPA Fallback GUI
│   │   ├── auth.py             # BCrypt Hashing, JWT & RBAC scoping
│   │   ├── config.py           # Configuration (Pydantic Settings)
│   │   ├── database.py         # SQLAlchemy DB Session Setup
│   │   ├── main.py             # FastAPI App Routings & Endpoints
│   │   ├── models.py           # Database Schemas (User, Asset, etc.)
│   │   ├── schemas.py          # Pydantic serialization schemas
│   │   └── worker.py           # Celery Task Configurations
│   ├── requirements.txt        # Backend dependencies
│   └── run.py                  # Master runner & DB admin account seeder
├── frontend/                   # Production Next.js App
│   ├── src/
│   │   ├── app/
│   │   │   ├── assets/         # Scope details & visual slider
│   │   │   ├── dashboard/      # Metrics and recharts widgets
│   │   │   ├── logs/           # Ledger & Cryptographic Verification UI
│   │   │   ├── login/          # Glassmorphism credentials panel
│   │   │   ├── globals.css     # Dark-mode design system stylesheet
│   │   │   ├── layout.tsx      # Outfit-font and page wraps
│   │   │   └── page.tsx        # Routing Auth guard
│   │   └── lib/
│   │       └── api.ts          # Axios-free Fetch API client
│   ├── package.json            # Frontend script dependencies
│   ├── tailwind.config.js      # Styling themes config
│   └── tsconfig.json           # Type validations
└── README.md                   # Setup manual
```

---

## Backend Installation & Setup

1. **Navigate to the Backend Directory:**
   ```bash
   cd backend
   ```

2. **Create and Activate a Virtual Environment:**
   - **Windows:**
     ```bash
     python -m venv venv
     .\venv\Scripts\activate
     ```
   - **Linux/macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright Browsers:**
   Playwright requires headless browser binaries to execute screenshots:
   ```bash
   playwright install chromium
   ```

5. **Configure Environment variables (`.env`):**
   Create a `.env` file under `backend/`:
   ```ini
   # DB URL (SQLite defaults locally if blank, Postgres ready)
   # DATABASE_URL=postgresql://user:pass@localhost:5432/defaceguard
   
   # BYOK AI Configuration (Gemini default, OpenAI / Anthropic supported)
   LLM_PROVIDER=gemini
   LLM_API_KEY=YOUR_GEMINI_API_KEY
   LLM_MODEL=gemini-1.5-flash
   
   # Alert SMTP Mail Details
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASSWORD=app_specific_password
   SMTP_FROM=alerts@defaceguard.com
   
   # Alert Webhooks
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
   DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
   
   # Task Queue Broker
   REDIS_URL=redis://localhost:6379/0
   ```

6. **Initialize the Server & Default Seed:**
   Execute `run.py`. This script sets up database files, initializes tables, seeds a default admin account, and hosts Uvicorn:
   ```bash
   python run.py
   ```
   * The server runs on **`http://127.0.0.1:8000`**.
   * Seed Administrator Profile: **`admin@defaceguard.local`** with password **`admin123`**.

---

## Running Background Workers (Celery & Redis)

1. **Launch Redis:**
   Ensure a Redis instance is active on port `6379`. For example, using Docker:
   ```bash
   docker run -d -p 6379:6379 redis
   ```

2. **Run Celery Task Worker:**
   Launch the Celery worker task processing scan loops:
   ```bash
   celery -A app.worker.celery_app worker --loglevel=info
   ```

> [!NOTE]
> **Automatic Threaded Fallback:**
> If Redis/Celery is not active, the API automatically executes scans asynchronously in standard FastAPI background worker threads (`BackgroundTasks`). Active scans will run seamlessly even without a running Redis instance!

---

## Next.js Frontend Installation & Setup

If you have Node.js (v18+) installed:

1. **Navigate to the Frontend Directory:**
   ```bash
   cd frontend
   ```

2. **Install Dependencies:**
   ```bash
   npm install
   ```

3. **Configure API URL in `.env.local`:**
   ```ini
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

4. **Start the Next.js Development Server:**
   ```bash
   npm run dev
   ```
   Open **`http://localhost:3000`** in your browser.

---

## Running Test Cases

Test the platform mechanics using pytest:
```bash
# Navigate to the backend directory and run:
pytest
```
This runs assertions on:
* Cryptographic Audit chain validation (including testing manual DB value modification to confirm it triggers tamper alerts).
* Header scanning grading rules.
* SSL scanner metrics.
* Security threat score calculations.
