# Checklist — 008-testing Estrategia de pruebas

- **Estado:** IMPLEMENTED

## Criterios de aceptación

- [x] Estrategia y fixtures documentadas.
- [x] Contract tests de explain-match y parse-search.
- [x] Suite sin red y reproducible.
- [x] Cobertura mínima alcanzada (97.31 % medido; umbral 97).
- [x] Pruebas de seguridad integradas.
- [x] CI ejecuta todo de forma bloqueante.

## Seguridad

- [x] Fixtures sin PII ni secretos reales.
- [x] Pruebas negativas de auth, PII y límites.
- [x] No usar credenciales reales en tests.
- [x] Registrar fallos sin volcar prompts sensibles.

## SDD y calidad

- [x] `spec.md`, `plan.md`, `task.md`, `checklist.md` y `evidence.md` actualizados.
- [x] `ruff check .` sin hallazgos.
- [x] `mypy src` sin errores.
- [x] `pytest` en verde y sin red.
- [x] Sin secretos, PII ni tokens en código, logs o fixtures.
- [x] Sin endpoints ni proveedores reales fuera de alcance.
- [x] Evidencia registrada antes de marcar IMPLEMENTED.
