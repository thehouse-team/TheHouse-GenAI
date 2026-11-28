# Tareas — 010-integration-thehouse Integración con TheHouse Backend

- **Estado:** IMPLEMENTED

> Plan aprobado el 2026-11-28. Ejecutado en `chore/final-closure` desde
> `origin/main` (`d7649c7`, PR #25). Sin staging: verificación en producción con datos
> sintéticos y coste $0.

## Contratos

- [x] Acordar schemas y versionado: `docs/contracts/openapi.json` y
      `docs/contracts/README.md`.
- [x] Acordar autenticación de servicio: `X-Service-Key` / `X-Request-ID`, con rotación
      mediante `GENAI_SERVICE_KEY_PREVIOUS`.

## Integración

- Cliente resiliente en Backend: **responsabilidad del Backend**, no se implementa aquí;
      sus contract tests y circuit breaker quedan pendientes de confirmar (no se marca
      como tarea cerrada en este repo).
- [x] Filtro PII y correlación: ya cubiertos en 005/007, documentados en `evidence.md`.
- [x] Contract tests del lado GenAI (`tests/test_contracts.py`, bloque 2).

## Validación

- [x] E2E en producción con datos sintéticos (sustituye a staging, que no existe).
- [x] Rollout, métricas y rollback: runbook en `docs/contracts/README.md` y spec 009.
- [x] Actualizar evidencia.

## Cierre

- [x] Actualizar `checklist.md` y `evidence.md` con resultados reales.
- [x] Ejecutar `ruff check .`, `mypy src`, `mypy --strict` del script de CI, `pytest`
      con cobertura, lock-drift, `git diff --check` y escaneo CJK.
- [x] Revisar seguridad y ausencia de secretos/PII.
- [x] Cambiar el estado a IMPLEMENTED solo al cumplir todo.
