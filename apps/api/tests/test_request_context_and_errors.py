import logging
from uuid import UUID

from fastapi import Body, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import create_app


class ExamplePayload(BaseModel):
    count: int


def _test_app() -> FastAPI:
    app = create_app()

    @app.post("/examples/{example_id}")
    def example(example_id: int, payload: ExamplePayload = Body()) -> dict[str, int]:
        return {"example_id": example_id, "count": payload.count}

    @app.get("/explode")
    def explode() -> None:
        raise RuntimeError("confidential source excerpt")

    return app


def test_request_id_is_generated_and_returned() -> None:
    response = TestClient(create_app()).get("/health")

    request_id = response.headers["X-Request-ID"]
    assert UUID(request_id).version == 4


def test_request_id_is_propagated() -> None:
    response = TestClient(create_app()).get(
        "/health",
        headers={"X-Request-ID": "upstream-request-123"},
    )

    assert response.headers["X-Request-ID"] == "upstream-request-123"


def test_validation_errors_use_error_envelope_without_echoing_input() -> None:
    response = TestClient(_test_app()).post(
        "/examples/not-an-integer",
        headers={"X-Request-ID": "validation-request"},
        json={"count": "confidential document text"},
    )

    assert response.status_code == 422
    assert response.headers["X-Request-ID"] == "validation-request"
    body = response.json()
    assert body["request_id"] == "validation-request"
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == "Request validation failed"
    assert {detail["location"][0] for detail in body["error"]["details"]} == {
        "body",
        "path",
    }
    assert "confidential document text" not in response.text


def test_http_errors_use_error_envelope() -> None:
    response = TestClient(create_app()).get(
        "/missing",
        headers={"X-Request-ID": "missing-request"},
    )

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "http_404", "message": "Not Found"},
        "request_id": "missing-request",
    }


def test_unhandled_errors_use_safe_error_envelope() -> None:
    response = TestClient(_test_app(), raise_server_exceptions=False).get(
        "/explode",
        headers={"X-Request-ID": "failure-request"},
    )

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "failure-request"
    assert response.json() == {
        "error": {
            "code": "internal_server_error",
            "message": "An unexpected error occurred",
        },
        "request_id": "failure-request",
    }
    assert "confidential source excerpt" not in response.text


def test_request_log_contains_metadata_but_not_body(caplog) -> None:
    caplog.set_level(logging.INFO, logger="uvicorn.error.legalrag.requests")

    response = TestClient(_test_app()).post(
        "/examples/42",
        headers={"X-Request-ID": "logged-request"},
        json={"count": 7, "document": "confidential document text"},
    )

    assert response.status_code == 200
    record = next(
        record
        for record in caplog.records
        if record.getMessage().startswith("http_request_completed ")
    )
    assert record.request_id == "logged-request"
    assert record.method == "POST"
    assert record.route == "/examples/{example_id}"
    assert record.status_code == 200
    assert record.duration_ms >= 0
    assert "confidential document text" not in caplog.text
