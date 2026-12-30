import os
from typing import Any

import requests


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
TIMEOUT_SECONDS = 300


class OllamaError(Exception):
    """An Ollama request could not be completed."""


class OllamaModelMissing(OllamaError):
    """The configured model is not installed in Ollama."""


def ask_model(question: str) -> str:
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": MODEL, "prompt": question, "stream": False},
            timeout=TIMEOUT_SECONDS,
        )
    except requests.Timeout as exc:
        raise OllamaError("Ollama timed out. Please try again when the local model is ready.") from exc
    except requests.ConnectionError as exc:
        raise OllamaError("Ollama is not running or is unreachable on this computer.") from exc
    except requests.RequestException as exc:
        raise OllamaError("The request to Ollama could not be completed.") from exc

    if response.status_code == 404:
        raise OllamaModelMissing(f"Ollama does not have model '{MODEL}'. Pull that model and try again.")
    try:
        response.raise_for_status()
        answer: Any = response.json().get("response")
    except (requests.RequestException, ValueError, AttributeError) as exc:
        raise OllamaError("Ollama returned an invalid or unsuccessful response.") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise OllamaError("Ollama returned an empty answer. Please try again.")
    return answer.strip()


def get_status() -> dict[str, str | bool]:
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        response.raise_for_status()
        payload = response.json()
        names = {item.get("name") for item in payload.get("models", []) if isinstance(item, dict)}
    except (requests.RequestException, ValueError, AttributeError):
        return {"status": "offline", "model": MODEL, "available": False}

    available = MODEL in names or f"{MODEL}:latest" in names
    return {
        "status": "ready" if available else "model_missing",
        "model": MODEL,
        "available": available,
    }
