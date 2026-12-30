# Local AI-Powered CRUD API

**Sainadh**

A FastAPI notes service backed by SQLite and SQLAlchemy, with a local Ollama endpoint that saves each successful question and answer.
It also includes an offline, responsive browser interface for notes and AI history.

## Architecture

```mermaid
flowchart LR
    Browser[Offline browser UI] -->|HTTP :8000| API[FastAPI]
    Docs[OpenAPI /docs] --> API
    API --> ORM[SQLAlchemy ORM]
    ORM --> DB[(SQLite app.db)]
    API -->|HTTP :11434| Ollama[Ollama local model]
    API -->|systemd service| Logs[journalctl]
```

## Requirements

- Ubuntu on WSL 2 with systemd enabled
- Python 3.10 or newer, Git, and Ollama
- `llama3.2:1b` (the guide's default model; selected because it is the guide's lightweight option and fits the available WSL memory)

## Install and run

Run these commands in Ubuntu. The project lives at `~/local-ai-api`.

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git curl zstd
curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable --now ollama
ollama pull llama3.2:1b
ollama list
cd ~/local-ai-api
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
export OLLAMA_MODEL=llama3.2:1b
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000/` for the showcase UI and `http://localhost:8000/docs` for the API. The default SQLite database is `app.db` in the project directory. Set `DATABASE_URL` to use another SQLite file if desired.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Confirm the API is responding |
| GET | `/ai/status` | Report live Ollama/model availability |
| POST | `/notes` | Create a note (201) |
| GET | `/notes` | List notes; optional `q` searches title and content |
| GET | `/notes/{note_id}` | Read one note (404 when missing) |
| PUT | `/notes/{note_id}` | Replace a note (404 when missing) |
| DELETE | `/notes/{note_id}` | Delete a note (404 when missing) |
| POST | `/ai/ask` | Ask the local model and save the successful answer |
| GET | `/ai/history` | Read persisted question and answer history |

Empty, whitespace-only, and oversized text is rejected. If Ollama is unavailable, times out, or does not have the configured model, `/ai/ask` returns 503 and creates no history record.

## Run as a service

The included `local-ai-api.service` uses the Linux username `haris` and the required `Restart=always` behavior. From `~/local-ai-api`:

```bash
sudo cp local-ai-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now local-ai-api
systemctl status local-ai-api
```

## Tests

Tests use an isolated temporary SQLite database and mock Ollama, so they do not need a running model:

```bash
source venv/bin/activate
pytest -q
```

GitHub Actions runs the same suite on pushes and pull requests.

## Problem faced and solution

The first WSL distribution check was denied with `E_ACCESSDENIED`, which prevented confirming the required Linux environment. An authorized WSL check succeeded; Ubuntu is available, systemd is running, and the Linux account is `haris`.

## Screenshots

The following captures show the running application and real Ollama/API responses.

![Local AI API showcase UI](screenshots/ui-showcase.png)

- screenshots/01-ollama-model-reply.png — ollama list and a real model reply
- screenshots/02-docs-endpoints.png — /docs endpoint list and a successful request
- screenshots/03-ai-history.png — successful /ai/ask answer and the matching saved history row
- screenshots/04-service-restart.png — active, enabled service with a new PID after `SIGKILL`
- screenshots/05-journalctl-requests.png — journal entries for successful health and notes requests
- screenshots/ui-mobile-preview.png — responsive interface at a 390 px viewport
