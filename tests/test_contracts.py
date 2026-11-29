"""Contract tests driven by the schema published at ``app.openapi()``.

The examples are validated against the published request schema before they are sent
through ``TestClient``. The committed export must match the live schema, so a contract
change cannot reach Backend without updating ``docs/contracts/openapi.json``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from thehouse_genai.api.app import create_app
from thehouse_genai.infrastructure.config import Settings
from thehouse_genai.providers.base import ProviderTimeoutError
from thehouse_genai.providers.fake import FakeProvider

REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[1]
EXPORTED_SCHEMA: Final[Path] = REPO_ROOT / "docs" / "contracts" / "openapi.json"
SERVICE_KEY: Final[str] = "test-service-key"

EXPLAIN_URL: Final[str] = "/api/v1/generative/explain-match"
PARSE_URL: Final[str] = "/api/v1/generative/parse-search"


def _explain_payload() -> dict[str, Any]:
    return {
        "matchScore": 87,
        "locale": "es-MX",
        "university": "UAEH-ESTE",
        "property": {
            "title": "Cuarto cerca de la universidad",
            "price": 2800,
            "currency": "MXN",
            "distanceKm": 1.2,
            "services": ["internet", "agua"],
        },
        "preferences": {
            "budgetMax": 3000,
            "currency": "MXN",
            "maxDistanceKm": 2.0,
            "essentialServices": ["internet"],
        },
    }


def _parse_payload() -> dict[str, Any]:
    return {
        "query": "Busco algo de máximo 3000 cerca de la UTTT con internet",
        "locale": "es-MX",
    }


_EXAMPLES: Final[dict[str, dict[str, Any]]] = {
    "explain-match": _explain_payload(),
    "parse-search": _parse_payload(),
}
_PATHS: Final[dict[str, str]] = {
    "explain-match": EXPLAIN_URL,
    "parse-search": PARSE_URL,
}


def _schema() -> dict[str, Any]:
    app = create_app(Settings(app_env="test", _env_file=None))
    return app.openapi()


def _resolve(doc: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    """Follow local ``$ref`` pointers to their component schema."""

    resolved = node
    while "$ref" in resolved:
        pointer = str(resolved["$ref"])
        assert pointer.startswith("#/components/schemas/"), pointer
        name = pointer.rsplit("/", 1)[-1]
        resolved = doc["components"]["schemas"][name]
    return resolved


def _validate(
    doc: dict[str, Any], node: dict[str, Any], value: Any, path: str = "body"
) -> list[str]:
    """Check a value against the subset of JSON Schema emitted by FastAPI."""

    resolved = _resolve(doc, node)

    if "anyOf" in resolved:
        branch_errors = [_validate(doc, branch, value, path) for branch in resolved["anyOf"]]
        return [] if any(not errors for errors in branch_errors) else [f"{path}: no branch matches"]

    errors: list[str] = []
    expected = resolved.get("type")

    if expected == "object":
        if not isinstance(value, dict):
            return [f"{path}: expected object"]
        properties: dict[str, Any] = resolved.get("properties", {})
        if resolved.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    errors.append(f"{path}.{key}: extra field")
        for key in resolved.get("required", []):
            if key not in value:
                errors.append(f"{path}.{key}: missing required field")
        for key, nested in value.items():
            if key in properties:
                errors.extend(_validate(doc, properties[key], nested, f"{path}.{key}"))
    elif expected == "array":
        if not isinstance(value, list):
            return [f"{path}: expected array"]
        if "minItems" in resolved and len(value) < resolved["minItems"]:
            errors.append(f"{path}: too short")
        if "maxItems" in resolved and len(value) > resolved["maxItems"]:
            errors.append(f"{path}: too long")
        items = resolved.get("items")
        if items is not None:
            for index, item in enumerate(value):
                errors.extend(_validate(doc, items, item, f"{path}[{index}]"))
    elif expected == "string":
        if not isinstance(value, str):
            return [f"{path}: expected string"]
        if "minLength" in resolved and len(value) < resolved["minLength"]:
            errors.append(f"{path}: too short")
        if "maxLength" in resolved and len(value) > resolved["maxLength"]:
            errors.append(f"{path}: too long")
        if "pattern" in resolved and re.fullmatch(resolved["pattern"], value) is None:
            errors.append(f"{path}: pattern mismatch")
    elif expected == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return [f"{path}: expected integer"]
    elif expected == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return [f"{path}: expected number"]
    elif expected == "boolean":
        if not isinstance(value, bool):
            return [f"{path}: expected boolean"]
    elif expected == "null" and value is not None:
        return [f"{path}: expected null"]

    if "const" in resolved and value != resolved["const"]:
        errors.append(f"{path}: const mismatch")
    if "enum" in resolved and value not in resolved["enum"]:
        errors.append(f"{path}: value outside enum")
    if expected in ("integer", "number") and not isinstance(value, bool):
        if "minimum" in resolved and value < resolved["minimum"]:
            errors.append(f"{path}: below minimum")
        if "maximum" in resolved and value > resolved["maximum"]:
            errors.append(f"{path}: above maximum")
    return errors


def _operation(doc: dict[str, Any], key: str) -> dict[str, Any]:
    return doc["paths"][_PATHS[key]]["post"]


def _request_schema(doc: dict[str, Any], key: str) -> dict[str, Any]:
    return _operation(doc, key)["requestBody"]["content"]["application/json"]["schema"]


def _response_schema(doc: dict[str, Any], key: str) -> dict[str, Any]:
    return _operation(doc, key)["responses"]["200"]["content"]["application/json"]["schema"]


def _client(provider: object) -> TestClient:
    app = create_app(
        Settings(
            app_env="test",
            service_key=SERVICE_KEY,
            genai_provider="fake",
            _env_file=None,
        )
    )
    app.state.provider = provider
    return TestClient(app)


def _provider(key: str, *, failing: bool = False) -> FakeProvider:
    if failing:
        return FakeProvider(error=ProviderTimeoutError())
    if key == "explain-match":
        return FakeProvider(
            text=json.dumps(
                {"explanation": "Coincidencia del 87% con tus preferencias."},
                ensure_ascii=False,
            )
        )
    return FakeProvider(
        text=json.dumps(
            {
                "filters": {
                    "maxBudget": 3000,
                    "currency": "MXN",
                    "university": "UTTT",
                    "essentialServices": ["internet"],
                    "petsAllowed": None,
                    "maxDistanceKm": None,
                }
            },
            ensure_ascii=False,
        )
    )


@pytest.mark.parametrize("key", ["explain-match", "parse-search"])
def test_valid_example_matches_the_published_request_schema(key: str) -> None:
    doc = _schema()

    assert _validate(doc, _request_schema(doc, key), _EXAMPLES[key]) == []


@pytest.mark.parametrize("key", ["explain-match", "parse-search"])
@pytest.mark.parametrize("location", ["top", "nested"])
def test_extra_fields_fail_schema_and_http_with_422(key: str, location: str) -> None:
    doc = _schema()
    payload = _EXAMPLES[key].copy()
    if location == "top":
        payload["unexpected"] = 1
    elif key == "explain-match":
        payload["property"] = {**payload["property"], "unexpected": 1}
    else:
        pytest.skip("parse-search has no nested object in its request")

    assert _validate(doc, _request_schema(doc, key), payload)

    with _client(_provider(key)) as client:
        response = client.post(_PATHS[key], json=payload, headers={"X-Service-Key": SERVICE_KEY})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("key", ["explain-match", "parse-search"])
def test_success_response_keeps_the_published_shape(key: str) -> None:
    doc = _schema()

    with _client(_provider(key)) as client:
        response = client.post(
            _PATHS[key], json=_EXAMPLES[key], headers={"X-Service-Key": SERVICE_KEY}
        )

    assert response.status_code == 200
    body = response.json()
    assert _validate(doc, _response_schema(doc, key), body) == []
    assert body["generated"] is True


@pytest.mark.parametrize("key", ["explain-match", "parse-search"])
def test_safe_fallback_keeps_the_published_shape(key: str) -> None:
    doc = _schema()

    with _client(_provider(key, failing=True)) as client:
        response = client.post(
            _PATHS[key], json=_EXAMPLES[key], headers={"X-Service-Key": SERVICE_KEY}
        )

    assert response.status_code == 200
    body = response.json()
    assert _validate(doc, _response_schema(doc, key), body) == []
    assert body["generated"] is False


def test_committed_openapi_export_matches_the_live_schema() -> None:
    doc = _schema()
    committed = EXPORTED_SCHEMA.read_text(encoding="utf-8")

    assert json.loads(committed) == doc
    assert committed == json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
