from unittest.mock import Mock

import requests
import pytest

from app import ai


def test_ask_model_sends_non_streaming_request(monkeypatch):
    response = Mock()
    response.status_code = 200
    response.json.return_value = {"response": " A clear answer. "}
    post = Mock(return_value=response)
    monkeypatch.setattr(ai.requests, "post", post)

    assert ai.ask_model("Question") == "A clear answer."
    assert post.call_args.kwargs["json"] == {
        "model": ai.MODEL, "prompt": "Question", "stream": False
    }
    assert post.call_args.kwargs["timeout"] == 300


@pytest.mark.parametrize("exception", [requests.Timeout("slow"), requests.ConnectionError("offline")])
def test_ask_model_translates_transport_failures(monkeypatch, exception):
    monkeypatch.setattr(ai.requests, "post", Mock(side_effect=exception))
    with pytest.raises(ai.OllamaError):
        ai.ask_model("Question")


def test_ask_model_identifies_missing_model(monkeypatch):
    response = Mock(status_code=404)
    monkeypatch.setattr(ai.requests, "post", Mock(return_value=response))
    with pytest.raises(ai.OllamaModelMissing):
        ai.ask_model("Question")


def test_status_reports_missing_model(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"models": [{"name": "other:latest"}]}
    monkeypatch.setattr(ai.requests, "get", Mock(return_value=response))
    assert ai.get_status()["status"] == "model_missing"
