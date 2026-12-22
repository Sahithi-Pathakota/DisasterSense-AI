# DisasterSense AI agent guide

## Run on Windows

From the project folder, open two VS Code terminals.

In the first terminal:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In the second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the address printed by Vite, usually http://localhost:5173.
If Python 3.11 is unavailable, check `py -0p` and install a supported Python version.

## Agents

- NLP uses keyword rules for hazard and urgency extraction. It can misread negation and unfamiliar names.
- Geo matches a small offline city list with approximate city-centre coordinates. It does not locate individual incidents. Supported cities are in `backend/app/geo_agent.py`.
- Vision optionally runs OpenAI CLIP zero-shot image classification. Install `python -m pip install -r requirements-vision.txt` from the activated backend terminal. The first request downloads large model files from Hugging Face. CPU inference may take time. Scores compare the supplied labels and cannot establish actual damage or safety.
- RAG defaults to keyword retrieval from a small local knowledge file with source links. For semantic RAG, install `python -m pip install -r requirements-rag.txt` and set `$env:RAG_MODE="semantic"` before starting the API. This uses Chroma and MiniLM embeddings, downloaded on first use. Optionally set `$env:RAG_GENERATE="1"` to generate a draft with FLAN-T5-small. Generated text may be inaccurate. Guidance is paraphrased from Ready.gov hazard pages and should be checked against current local instructions.

Use the Agent Workspace on the dashboard to run NLP, Geo and RAG together. Select an image and choose Analyze image for the optional Vision Agent. The analysis is separate from saved incident reports. No messages are sent to authorities. The system is for educational decision support and requires human review.

## Tests

From the backend directory run `python -m unittest discover -s tests`. These tests cover the offline rules and input validation, not CLIP model accuracy or live services.

## Model and sources

CLIP model card https://huggingface.co/openai/clip-vit-base-patch32

Guidance sources https://www.ready.gov/floods and https://www.ready.gov/earthquakes and the links in `backend/app/knowledge.json`. CLIP is a research model and needs domain-specific evaluation before any operational use.
