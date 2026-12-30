from app import ai, main


def test_health_and_docs(client):
    assert client.get("/health").json() == {"status": "ok"}
    schema = client.get("/openapi.json").json()
    assert {"/notes", "/notes/{note_id}", "/ai/ask", "/ai/history"}.issubset(schema["paths"])


def test_showcase_assets_are_served_by_fastapi(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Folio — Local note studio" in page.text
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_notes_crud_and_search(client):
    created = client.post("/notes", json={"title": "Launch plan", "content": "Ship a calm, useful API."})
    assert created.status_code == 201
    note = created.json()
    assert client.get("/notes").json()[0]["id"] == note["id"]
    assert len(client.get("/notes", params={"q": "calm"}).json()) == 1
    assert client.get("/notes", params={"q": "missing"}).json() == []
    assert client.get(f"/notes/{note['id']}").json()["title"] == "Launch plan"

    updated = client.put(
        f"/notes/{note['id']}", json={"title": "Launch notes", "content": "A refined plan."}
    )
    assert updated.status_code == 200
    assert updated.json()["content"] == "A refined plan."
    assert client.delete(f"/notes/{note['id']}").status_code == 204
    assert client.get("/notes").json() == []


def test_missing_note_endpoints_return_404(client):
    assert client.get("/notes/404").status_code == 404
    assert client.put("/notes/404", json={"title": "Still missing", "content": "No row."}).status_code == 404
    assert client.delete("/notes/404").status_code == 404


def test_empty_whitespace_and_oversized_input_are_rejected(client):
    cases = [
        {"title": "", "content": "valid"},
        {"title": "   ", "content": "valid"},
        {"title": "valid", "content": " "},
        {"title": "x" * 201, "content": "valid"},
        {"title": "valid", "content": "x" * 20_001},
    ]
    for payload in cases:
        assert client.post("/notes", json=payload).status_code == 422
    assert client.post("/ai/ask", json={"question": "  "}).status_code == 422
    assert client.post("/ai/ask", json={"question": "x" * 5_001}).status_code == 422


def test_ai_answer_is_saved_and_returned(client, monkeypatch):
    monkeypatch.setattr(main.ai, "ask_model", lambda question: f"Local answer to: {question}")
    response = client.post("/ai/ask", json={"question": "What is an API?"})
    assert response.status_code == 201
    saved = response.json()
    assert saved["question"] == "What is an API?"
    assert saved["answer"] == "Local answer to: What is an API?"
    assert saved["created_at"]
    history = client.get("/ai/history").json()
    assert history == [saved]


def test_ai_failure_returns_503_and_saves_nothing(client, monkeypatch):
    def unavailable(_question):
        raise ai.OllamaError("Ollama is not running or is unreachable on this computer.")

    monkeypatch.setattr(main.ai, "ask_model", unavailable)
    response = client.post("/ai/ask", json={"question": "Do not save this"})
    assert response.status_code == 503
    assert "Ollama" in response.json()["detail"]
    assert client.get("/ai/history").json() == []


def test_missing_model_returns_503_and_saves_nothing(client, monkeypatch):
    def missing(_question):
        raise ai.OllamaModelMissing("Ollama does not have model 'llama3.2:1b'. Pull that model and try again.")

    monkeypatch.setattr(main.ai, "ask_model", missing)
    response = client.post("/ai/ask", json={"question": "Do not save this either"})
    assert response.status_code == 503
    assert "model" in response.json()["detail"]
    assert client.get("/ai/history").json() == []


def test_ai_status_uses_live_ollama_state(client, monkeypatch):
    monkeypatch.setattr(main.ai, "get_status", lambda: {"status": "offline", "model": "llama3.2:1b", "available": False})
    assert client.get("/ai/status").json() == {
        "status": "offline", "model": "llama3.2:1b", "available": False
    }
