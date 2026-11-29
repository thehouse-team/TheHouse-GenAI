# Plan — 008-testing Estrategia de pruebas

- **Estado:** IMPLEMENTED (plan aprobado por el usuario el 2026-11-28)
- **Depende de:** 001-foundation, 002-provider-abstraction
- **Rama:** `chore/final-closure`, desde `origin/main` (`d7649c7`, PR #25)

## Enfoque técnico

1. Mantener pruebas rápidas por capa y pocas integraciones.
2. Reutilizar las fixtures y los dobles ya versionados en lugar de duplicarlos.
3. Probar los contratos contra `app.openapi()`, no contra una copia del esquema.
4. Cerrar la cobertura con una puerta medible y bloqueante en CI.

## Estrategia por capas

| Capa | Qué cubre | Dónde vive |
| --- | --- | --- |
| Unitaria | `domain/` y `application/`, sin FastAPI ni red | `tests/test_domain_match_explanation.py`, `tests/test_domain_search_filters.py`, `tests/test_explain_match.py`, `tests/test_parse_search.py`, `tests/test_providers.py`, `tests/test_retrying_provider.py` |
| Integración | HTTP con `TestClient` y `Settings(app_env="test", _env_file=None)`, proveedor `FakeProvider` o `MockTransport` | `tests/test_generative_api.py`, `tests/test_parse_search_api.py`, `tests/test_provider_adapter.py`, `tests/conftest.py` (`client`) |
| Contrato | Esquema publicado por `app.openapi()`: ejemplos válidos, campos extra → 422 y forma de la respuesta 200 | `tests/test_contracts.py`, `docs/contracts/openapi.json`, `scripts/export_openapi.py` |
| Seguridad | Auth negativa, PII, límites, inyección, moderación y headers | `tests/test_auth.py`, `tests/test_key_rotation.py`, `tests/test_pii_allowlist.py`, `tests/test_parse_search_pii.py`, `tests/test_rate_limit.py`, `tests/test_generative_api.py`, `tests/test_prompt_injection_corpus.py`, `tests/test_search_query_corpus.py`, `tests/test_security_headers.py`, `tests/test_security_logging.py`, `tests/test_moderation_output.py`, `tests/test_gemini_safety.py` |
| Smoke (opt-in) | Scripts manuales con credencial real, nunca en CI | `scripts/smoke_provider.py`, `scripts/smoke_parse_search.py` |

## Fixtures y datos canónicos

- Comunes: `tests/conftest.py` (`settings`, `client`, guard de red).
- Corpi: `tests/fixtures/prompt_injection_corpus.json`,
  `tests/fixtures/search_query_corpus.json`, `tests/fixtures/moderation_benign_corpus.json`.
- Payload canónico de `explain-match`: `tests/test_generative_api.py::_payload()`.
- Payload canónico de `parse-search`: `tests/test_parse_search_api.py`.
- Proveedor falso compartido: `thehouse_genai.providers.fake.FakeProvider`.

## Pasos previstos

1. Documentar estrategia, capas y convenciones en este plan.
2. Añadir `tests/test_contracts.py` y el exportador de `openapi.json`.
3. Reforzar el guard de red (socket + transport httpx; `MockTransport` permitido).
4. Añadir `pytest-cov` a dependencias de desarrollo desde la versión verificada en PyPI,
   regenerar `requirements-dev.lock` con el comando literal de su cabecera y medir la
   cobertura real antes de fijar el umbral.
5. Hacer que el job `quality` del CI ejecute pytest con cobertura de forma bloqueante.
6. Documentar seguridad ya cubierta y la deuda del warning de Starlette.
7. Actualizar SDD, `memoria.md` y evidencia; marcar la spec IMPLEMENTED.

## Archivos previstos

- `tests/test_contracts.py`, `tests/conftest.py`, `tests/test_ci_security.py`
- `scripts/export_openapi.py`, `docs/contracts/openapi.json`
- `pyproject.toml`, `requirements-dev.lock` (NO `requirements.lock`)
- `.github/workflows/ci.yml`, `specs/008-testing/*`, `memoria.md`

## Riesgos y mitigaciones

| Riesgo | Mitigación |
| --- | --- |
| Tests frágiles | Fixtures pequeñas y contratos explícitos. |
| Falsa confianza por mocks | Casos de integración con `TestClient` y `FakeProvider`/`MockTransport`. |
| Cobertura como objetivo vacío | Umbral fijado un entero por debajo de la medición real, en rutas críticas. |
| Flakiness | Sin red, sin sleeps reales y datos deterministas. |
| Deriva del esquema publicado | Prueba que compara `docs/contracts/openapi.json` con `app.openapi()`. |

## Puerta de salida

- Criterios de aceptación verificados y checklist completo.
- `ruff check .`, `mypy src`, `mypy --strict .github/ci/revision_status.py`, `pytest`
  con cobertura, lock-drift, `git diff --check` y escaneo CJK en verde.
- Evidencia registrada, sin secretos y con revisión de seguridad cuando aplique.
- Solo entonces se cambia el estado a IMPLEMENTED.
