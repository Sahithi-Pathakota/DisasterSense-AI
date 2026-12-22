# Major Project - DisasterAI

For the Vision, NLP, Geo and RAG modules, installation and testing instructions, see [AGENTS_GUIDE.md](AGENTS_GUIDE.md).

DisasterSense AI is a disaster management website MVP for collecting and reviewing incident reports. It has a React dashboard and FastAPI backend. The website also opens in browser demo mode without Docker or the backend: it shows fictional sample reports and saves reports in that browser's local storage.

Sample records are fictional. This MVP is not an emergency alert service; verify information with official local authorities.

## First objectives implemented

1. **Web-based disaster monitoring and decision support:** dashboard totals by severity, searchable/filterable incoming reports, report-specific suggested review steps, live situation context, and source links. Suggestions are transparent triage aids for a human reviewer.
2. **Multi-source situational context:** reports, attached image evidence, coordinates and OpenStreetMap views, Open-Meteo conditions/forecast, and official IMD cyclone bulletins. Image evidence is retained and shown with its report; it is not automatically interpreted.

Images are saved on the local backend and associated with reports when the API is running; browser-only fallback stores them with demo reports in local browser storage. There is no image recognition in this MVP. Weather is contextual forecast data, not an official warning. External weather and map views need an internet connection.

## Module 1: rule-based NLP baseline

The dashboard includes a sample emergency report and an **Analyze report** button. The React page sends report text to `POST /api/nlp/analyze`; Python keyword rules in `backend/app/nlp_agent.py` return the disaster type, location, urgency, reason, and matched keywords. This is not BERT or a trained AI model. The API can start while PostgreSQL is unavailable so this module can be tried before the database is configured.

To run both parts, start the backend in one VS Code terminal using the backend setup below, then start the frontend in another terminal using the Quick preview commands. If the backend isn't running, incident tracking remains in browser demo mode, but Python NLP analysis will show a prompt to start the API.

## Module 2: Weather Agent and current cyclone bulletin

The Weather Agent has a deterministic sample-data route and a live Open-Meteo route. The dashboard lets you enter latitude/longitude, fetches current temperature, humidity, rain and wind plus hourly precipitation for the next 24 hours, then shows the summed rainfall and prototype risk band. Its risk mapping uses IMD observed daily rainfall bands as reference (Low below 64.5 mm, Moderate 64.5–115.5 mm, High at or above 115.6 mm). Applying observed-rainfall bands to a forecast is only an educational indicator; rainfall alone cannot determine flood danger and this is not an IMD warning.

The Cyclone Forecast panel reads the newest PDF linked by IMD's live cyclone bulletin archive and displays its issue time and forecast track. A refresh button fetches the archive again. If the source format or connection changes, the panel reports that the feed is unavailable and links to IMD. Use the linked IMD bulletin and local authorities for safety decisions.

Historical cyclone tracks are included under `datasets/`. The project uses NOAA NCEI's IBTrACS v04r01 North Indian (`NI`) subset because it is a primary, documented archive containing historical best-track data across tropical cyclone agencies. It supports historical context and track exploration; it does not predict the current storm. Source, DOI, selection rationale, and limitations are in `datasets/README.md`.

## Quick preview in VS Code

Open a terminal in the project folder and start only the website:

```powershell
cd frontend
npm install
npm run dev
```

Open the local address Vite prints, usually `http://localhost:5173`. Without the backend, the dashboard uses sample reports and saves any new reports in that browser on this computer.

## Full local setup

When PostgreSQL is available, reports use it. If PostgreSQL is not running, the backend automatically falls back to a local SQLite file at `backend/disastersense.db`, so report intake, dashboard views, and image evidence remain usable without Docker. Browser-only mode is used only when the API itself is unavailable.

## 1. Check the tools

Open PowerShell in this project folder and run:

```powershell
py --version
node --version
npm --version
```

Use Python 3.11 or newer and a current Node.js LTS release. These commands only check what is installed; they do not install anything.

## 2. Start the database

Install and open Docker Desktop, then from the project root (the folder containing `docker-compose.yml`) start the local database:

```powershell
docker compose up -d db
```

This starts PostgreSQL with PostGIS enabled and stores its data in a Docker volume. The database port is bound to this computer only. The included password is for local development; do not expose this database to the internet or reuse the password in a deployed system.

## 3. Start the backend

In a PowerShell window:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

If PowerShell blocks activation, run this once in that window and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Open `http://127.0.0.1:8000/docs` to explore the API. The health endpoint is `http://127.0.0.1:8000/api/health`.

## 4. Start the React dashboard

Keep the backend window running. Open a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Open the local address Vite prints, usually `http://localhost:5173`. Add a report in the form; it should appear in Recent reports. Keep both windows open while using the MVP.

## What is implemented

- SQLAlchemy persistence through PostgreSQL, with automatic local SQLite fallback; records survive backend restarts
- PostGIS-enabled local database ready for later spatial queries
- FastAPI health endpoint and incident list/create/detail endpoints
- Basic validation for incident fields and severity
- Optional latitude/longitude and a source name for each report
- React dashboard with sample reports, refresh, and a create-report form
- Situation summary, severity filter, and transparent rules-based review prompt
- OpenStreetMap view and Open-Meteo current weather lookup for the first report with coordinates
- JPG/PNG/WebP/GIF report evidence upload, local backend file storage, and report-linked image display (maximum 3 MB)
- Coordinate-based report location selection and OpenStreetMap map context
- Severity counts and transparent human-review suggestions on each incident
- Python rule-based NLP endpoint and dashboard analyzer for emergency reports
- Weather Agent sample-data mode and live Open-Meteo current/24-hour rainfall assessment endpoint
- Dashboard controls for latitude/longitude, live lookup, sample data, source, and risk limitations
- Refreshable official IMD cyclone bulletin card with issue time and forecast track
- NOAA NCEI IBTrACS v04r01 North Indian historical cyclone CSV with provenance documentation
- CORS configured for the local Vite development server

## What comes next

1. Add database migrations before changing the schema on an existing database. This starter creates its initial table automatically.
2. Add authentication and role permissions before accepting reports from other people.
3. Add data verification and a historical-track visualization for the included NOAA IBTrACS North Indian subset.
4. Add one model-backed capability at a time, recording its source and confidence. Keep human review in the loop for emergency recommendations.
5. Add ChromaDB/RAG after collecting a small set of trusted documents and a way to show citations.
6. Add LangGraph orchestration only after the single API workflow is stable; start with a simple workflow before separate agents.

This MVP does not use BERT, ChromaDB, LangGraph, xBD, CrisisMMD, social media feeds, or trained machine-learning models yet. Historical IBTrACS records are not used to generate live forecasts. PostgreSQL/PostGIS support is prepared for backend storage, while the browser dashboard and Python APIs can start without a database.
