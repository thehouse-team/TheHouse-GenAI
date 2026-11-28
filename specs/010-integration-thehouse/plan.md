# Plan — 010-integration-thehouse Integración con TheHouse Backend

- **Estado:** IMPLEMENTED (plan aprobado el 2026-11-28; activa durante este bloque)
- **Depende de:** 002, 003, 004, 005, 007, 008
- **Rama:** `chore/final-closure`, desde `origin/main` (`d7649c7`, PR #25)

## Decisiones de alcance

1. **No existe staging.** La verificación se hizo en producción
   (`ca-thehouse-genai-u2`, ingreso interno, clave de servicio) con datos sintéticos y
   coste $0. No se inventa evidencia de un entorno que no existe.
2. El alcance de esta spec es **el lado GenAI**. Los contract tests del repo del Backend
   y su circuit breaker quedan registrados como responsabilidad del Backend, pendientes
   de confirmar; no se marcan como hechos.
3. La spec 012 (breakdown de ML) queda como mejora futura por decisión del equipo del
   2026-11-27. No se activa ni se implementa.
4. No se añaden proveedores, secretos, endpoints nuevos ni dependencias nuevas.

## Enfoque técnico

1. Documentar el contrato HTTP para Backend en `docs/contracts/README.md` y publicar el
   esquema exportado por el bloque 2 (`docs/contracts/openapi.json`).
2. Recoger la evidencia real de producción ya reportada (auth, E2E, timeouts,
   fallback), sin generar nuevos request_id.
3. Documentar timeouts/reintentos de GenAI frente al cliente del Backend y dejar el
   circuit breaker como responsabilidad ajena.
4. Completar el runbook operativo y el rollback apoyándose en la spec 009.

## Archivos previstos y utilizados

- `docs/contracts/README.md`, `docs/contracts/openapi.json` (este bloque y el anterior).
- `tests/test_contracts.py` (lado GenAI, bloque 2).
- `specs/010-integration-thehouse/*`, `memoria.md`.
- Referencia operativa: `specs/009-ci-cd/evidence.md`, `.github/workflows/rollback.yml`.

## Estrategia de pruebas

- Contrato de ambos endpoints validado contra `app.openapi()` en el lado GenAI.
- Auth negativa y límites ya cubiertos en la suite (inventario en `specs/008-testing/evidence.md`).
- E2E real en producción con datos sintéticos, según la evidencia registrada.
- Smoke manual opt-in fuera de CI (`scripts/smoke_provider.py`, `scripts/smoke_parse_search.py`).

## Riesgos y mitigaciones

| Riesgo | Mitigación |
| --- | --- |
| Acoplamiento de contratos | Esquema versionado y prueba de deriva del export. |
| Cascada por lentitud | 6 s en GenAI frente a 8 s en Backend; reintento acotado; plantilla en Backend. |
| Arranque en frío | `minReplicas=0` por coste $0; arranque >17 s mitigado por la plantilla del Backend. |
| PII en tránsito | Redacción previa en 005; sin prompts ni respuestas en logs. |
| Deriva operativa | Runbook con consulta por `request_id`, `exec`, revisiones y rotación de clave. |

## Puerta de salida

- Criterios verificados en el alcance GenAI y evidencia real registrada.
- Gates en verde (docs no cambian código, pero se ejecutan de nuevo).
- Sin secretos ni PII; lo que pertenece al Backend queda marcado como pendiente.
