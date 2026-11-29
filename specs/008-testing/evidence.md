# Evidencia — 008-testing Estrategia de pruebas

- **Estado:** IMPLEMENTED
- **Fecha:** 2026-11-28
- **Implementación:** `chore/final-closure`, desde `origin/main` (`d7649c7`, PR #25)

## Resultado

Spec activada con plan aprobado el 2026-11-28 y cerrada el mismo día. Todo lo que sigue
es salida real de la ejecución local, sin red y sin credenciales.

## Estrategia y fixtures

- Estrategia por capas documentada en `plan.md`: unitaria (sin FastAPI ni red),
  integración (`TestClient`), contrato (`app.openapi()`), seguridad/injection y smoke
  opt-in (`scripts/smoke_provider.py`, `scripts/smoke_parse_search.py`, nunca en CI).
- Fixtures compartidas: `tests/conftest.py` (`settings`, `client`), corpi en
  `tests/fixtures/` y `FakeProvider` en `src/thehouse_genai/providers/fake.py`. No se
  añadieron corpi nuevos: se reutilizan los ya versionados.

## Contratos

- `tests/test_contracts.py` valida los ejemplos canónicos de `explain-match` y
  `parse-search` contra el esquema publicado por `app.openapi()`. Incluye campos extra
  en la raíz y en objetos anidados (el caso `parse-search` sin objeto anidado se marca
  `skip`, de ahí el skip de la suite), verificación HTTP de 422 con el sobre estándar y
  comprobación de la forma exacta de la respuesta 200 tanto con `generated=true` como
  con `generated=false` (fallback del proveedor).
- `scripts/export_openapi.py` genera `docs/contracts/openapi.json` con
  `json.dumps(..., sort_keys=True)`; la prueba `test_committed_openapi_export_matches_the_live_schema`
  falla si el archivo versionado difiere del esquema actual (por contenido y por bytes).

## Suite sin red

- `tests/conftest.py::block_network` ya bloqueaba conexiones y resoluciones DNS fuera
  de loopback. Se añade `block_http_transport` (autouse), que sustituye
  `httpx.HTTPTransport.handle_request` y `httpx.AsyncHTTPTransport.handle_async_request`
  por funciones que lanzan `RuntimeError`. `httpx.MockTransport` y el transporte ASGI
  de `TestClient` siguen funcionando.
- `tests/test_offline_guard.py` comprueba ambos lados: el transporte real se rechaza y
  `MockTransport` responde 200.

## Cobertura y locks

- Versión de `pytest-cov`: **7.1.0**, verificada el 2026-11-28 en
  `https://pypi.org/pypi/pytest-cov/json` (no elegida de memoria). Añadida a
  `[project.optional-dependencies] dev` como `pytest-cov>=7.1.0,<8`.
- `requirements-dev.lock`: regenerado con el comando literal de su cabecera,
  `uv pip compile pyproject.toml --universal --generate-hashes --python-version 3.12 --extra dev -o requirements-dev.lock`.
  Compilado dos veces: SHA256 del archivo `2d0124a822fd19f834064e0bc255c7741015c3c3`
  antes y después, idéntico.
- `requirements.lock`: regenerado con su propio comando de cabecera; SHA256
  `7a87e3665482b93d019f3f81cf3e35b26ec1d364d50441cd7b39a1b675582b82` antes y después,
  byte a byte idéntico al de `HEAD`. No se modificó.
- Lock-drift ejecutado localmente como el job del CI (mismos dos comandos `uv` y
  comparación de locks) sin deriva.
- Cobertura total medida: **97.31 %** (2305 sentencias, 62 sin cubrir). Umbral fijado
  en `--cov-fail-under=97`, el entero inmediatamente inferior a la medida. Supera 85,
  así que no hizo falta avisar antes de fijarlo.
- El job `quality` ejecuta `pytest --cov-report=term-missing` de forma bloqueante; la
  cobertura se activa desde `addopts` de `pyproject.toml`, así que la `pytest` local
  aplica el mismo umbral. `tests/test_ci_security.py` verifica que el paso de Pytest no
  sea `continue-on-error`, que no haya `pip install pytest-cov` suelto y que
  `pytest-cov` llegue desde `requirements-dev.lock` con `--require-hashes`.

## Seguridad ya cubierta (sin duplicar)

| Tema | Archivos que ya lo cubren |
| --- | --- |
| Auth negativa (401, clave ausente/incorrecta, auth antes que validación) | `tests/test_auth.py`, `tests/test_generative_api.py`, `tests/test_generative_api.py::test_auth_is_evaluated_before_body_validation` |
| Rotación de clave de servicio | `tests/test_key_rotation.py` |
| PII y redacción | `tests/test_pii_allowlist.py`, `tests/test_parse_search_pii.py`, `tests/test_observability_leak_checks.py` |
| Límites (413 por tamaño, 422 por validación, 429 por rate limit) | `tests/test_generative_api.py`, `tests/test_parse_search_api.py`, `tests/test_rate_limit.py` |
| Prompt injection y moderación | `tests/test_prompt_injection_corpus.py`, `tests/test_search_query_corpus.py`, `tests/test_parse_search_moderation.py`, `tests/test_moderation_output.py`, `tests/test_gemini_safety.py` |
| Headers y logs sin secretos | `tests/test_security_headers.py`, `tests/test_security_logging.py` |

No se crearon pruebas de seguridad nuevas: la spec cierra documentando la cobertura
existente, que la suite ejecuta íntegra.

## Deuda (e) — StarletteDeprecationWarning

`fastapi.testclient` importa `starlette.testclient`, que emite
`StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated;
install httpx2 instead`. Es el único warning de la suite y viene de las dependencias
de runtime fijadas en los locks, no del código del servicio. Arreglarlo exigiría
cambiar dependencias de runtime (FastAPI/Starlette/httpx) fuera de esta spec, así que
**no se hace**. No afecta al comportamiento ni al contrato; queda registrado como deuda.

## Gates (salida real)

| Gate | Resultado |
| --- | --- |
| `ruff check .` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py scripts/export_openapi.py` | sin errores en 2 archivos |
| `pytest` (con cobertura desde `addopts`) | 1208 passed, 1 skipped, 1 warning |
| Cobertura | 97.31 % (umbral 97) |
| Lock-drift local | sin deriva; `requirements.lock` SHA256 idéntico |
| `git diff --check` | limpio |
| Escaneo CJK/ancho completo (archivos versionados, sin `moderation_lexicon.json`) | 0 hallazgos |

Commit: `test: close spec 008 with contracts, offline guard and coverage gate`.
