# Checklist — 010-integration-thehouse Integración con TheHouse Backend

- **Estado:** IMPLEMENTED

## Criterios de aceptación

- [x] Contrato aprobado y contract tests en el lado GenAI. Los del repo del Backend
      son responsabilidad del Backend, pendientes de confirmar (no se marcan como hechos).
- [x] Auth de servicio verificada en producción (no existe staging).
- [x] Timeouts y reintentos de GenAI verificados. Circuit breaker: responsabilidad del
      Backend, pendiente de confirmar.
- [x] Fallback seguro verificado.
- [x] E2E en producción con datos sintéticos y coste $0.
- [x] Runbook y rollback documentados.

## Seguridad

- [x] Sin secretos en Android; el cliente nunca conoce la credencial de servicio.
- [x] Filtro de PII antes de la llamada (responsabilidad ya implementada en 005).
- [x] Sin logs de prompts/respuestas completos.
- [x] Rate limit y cuotas alineados con Backend (429 = sin explicación).

## SDD y calidad

- [x] `spec.md`, `plan.md`, `task.md`, `checklist.md` y `evidence.md` actualizados.
- [x] `ruff check .` sin hallazgos.
- [x] `mypy src` sin errores.
- [x] `pytest` en verde y sin red.
- [x] Sin secretos, PII ni tokens en código, logs o fixtures.
- [x] Sin endpoints ni proveedores reales fuera de alcance.
- [x] Evidencia registrada antes de marcar IMPLEMENTED.
