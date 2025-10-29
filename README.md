# Tracker v1

A Dash + Mantine portfolio tracker.
Goal: interactive view over investments, fees, dividends, etc.

---

## 1. Quick start

### Create & activate virtual environment (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1


copy .env.example .env


Project Layout
Tracker_v1/
│  app.py              # Dash entry point (runs the app)
│  README.md
│  .env.example        # template for runtime config
│  .gitignore
│  .gitattributes
│  .editorconfig
│
├─ .vscode/
│     settings.json    # workspace settings (format on save, etc.)
│
├─ venv/               # local virtual environment (not committed)
└─ .env                # local secrets/config (not committed)

Future Layout
src/
  app.py               # main Dash app
  components/          # reusable UI pieces
  pages/               # subpages like /dividends, /fees
  config/              # settings, env loader, constants
assets/                # custom CSS, logos, etc.


python -m src.app
