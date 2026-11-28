# Tareas — 008-testing Estrategia de pruebas

- **Estado:** IMPLEMENTED

> Plan aprobado el 2026-11-28. Ejecutado en `chore/final-closure` desde
> `origin/main` (`d7649c7`, PR #25).

## Diseño

- [x] Definir pirámide y cobertura mínima (97 %, un entero por debajo de 97.31 %).
- [x] Definir fixtures y datos canónicos (existentes, documentados en `plan.md`).

## Implementación

- [x] Crear fake provider y fixtures compartidas (ya existían; se documentan).
- [x] Añadir contract tests (`tests/test_contracts.py` + `docs/contracts/openapi.json`).
- [x] Añadir pruebas de seguridad y regresión (inventario en `evidence.md`, sin duplicar).

## Cierre

- [x] Configurar cobertura en CI (`pytest-cov==7.1.0` desde el lock, gate bloqueante).
- [x] Verificar determinismo y documentar (guard de red y de transport httpx).
- [x] Actualizar evidencia.

## Cierre

- [x] Actualizar `checklist.md` y `evidence.md` con resultados reales.
- [x] Ejecutar `ruff check .`, `mypy src`, `mypy --strict` del script de CI, `pytest`
      con cobertura, lock-drift, `git diff --check` y escaneo CJK.
- [x] Revisar seguridad y ausencia de secretos/PII.
- [x] Cambiar el estado a IMPLEMENTED solo al cumplir todo.
