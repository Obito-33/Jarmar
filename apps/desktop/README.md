# MODX Desktop Dashboard (v0.1)

A local React + TypeScript dashboard for MODX. It currently includes:
- Dark desktop workspace UI with module navigation.
- Live backend health and model-configuration status.
- AI chat connected to the local FastAPI `/api/chat` endpoint.
- Responsive layout for narrower screens.

## Run

Open two terminals from the repository root.

### Terminal 1 — backend

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item .env.example .env
uvicorn backend.api.main:app --host 127.0.0.1 --port 8765
```

Edit `.env` and set an authorized OpenAI-compatible endpoint and model, or a local model server. Keep your real API key only in the ignored local `.env` file.

### Terminal 2 — desktop dashboard

```powershell
cd apps/desktop
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Build check

```powershell
npm run build
```

## Notes

- The dashboard is a browser-based local development app at this stage, not yet a packaged Windows executable.
- The API must stay bound to `127.0.0.1`.
- PC control, Android pairing, repository write operations and autonomous actions are roadmap items, not active capabilities in this UI.
