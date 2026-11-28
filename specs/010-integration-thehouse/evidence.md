# Evidencia — 010-integration-thehouse Integración con TheHouse Backend

- **Estado:** IMPLEMENTED
- **Fecha:** 2026-11-28
- **Implementación:** `chore/final-closure`, desde `origin/main` (`d7649c7`, PR #25)

## Resultado

Spec activada con plan aprobado y cerrada el 2026-11-28. El cambio es documental: el
contrato para Backend y la evidencia de producción ya reportada. No se inventan
request_id, revisiones ni resultados nuevos; no se abren llaves ni secretos.

## Decisiones de alcance

- **No existe staging.** La verificación se realizó en producción
  (`ca-thehouse-genai-u2`, ingreso interno, clave de servicio) con datos sintéticos y
  coste $0. Los criterios que decían «staging» se verifican con esa evidencia real.
- Alcance: **solo el lado GenAI**. Los contract tests del repo del Backend y su circuit
  breaker son responsabilidad del Backend y quedan **pendientes de confirmar**: no se
  marcan como hechos ni se comprueba código ajeno a este repositorio.
- La spec 012 (breakdown de ML) queda como mejora futura por decisión del equipo del
  2026-11-27. No se activa, no se implementa y los borradores de plan que circularon
  quedan anulados.
- Sin nuevos proveedores, endpoints, secretos ni dependencias.

## Criterio 1 — Contrato

- `docs/contracts/README.md`: endpoints `explain-match` y `parse-search`, headers
  `X-Service-Key` y `X-Request-ID`, ejemplos request/response de ambos (incluido
  `generated=false`), tabla cerrada de `fallback_reason` con `UNMET_CLAIM`, códigos
  401/413/422/429/503 con la acción de Backend (429 = sin explicación, **no error de
  usuario**), timeouts, reintentos y runbook.
- `docs/contracts/openapi.json`: esquema exportado desde `app.openapi()` en el bloque 2;
  `tests/test_contracts.py` falla si el archivo versionado difiere del esquema vivo.
- Los contract tests del Backend no están en este repositorio: responsabilidad del
  Backend, pendiente de confirmar.

## Criterio 2 — Auth de servicio y E2E

Evidencia real reportada, sin añadir ningún ID:

- **2026-11-25 UTC, Backend → GenAI por red interna:**
  `2885e2024bf847a2b6e5f3437a100b62` (02:37:43, `PROVIDER_UNAVAILABLE` → fallback
  `PROVIDER_ERROR`, 200 `generated=false`); `017f8e7ce2f8453099ff3fb356aa71ef` y
  `1aaa95f384784c2c82fe4b7cbd2d09fc` (sin respuesta en 8 s durante arranque en frío
  >17 s; Backend usó plantilla).
- **2026-11-27 ~05:01 UTC, revisión `0000011`, medido en Backend:**
  `nv24-svc-wake-84b3aef7dd1b` (despertar, plantilla); `nv24-svc-9e2a95b65653`,
  `nv24-svc-dc37912992c5`, `nv24-svc-a3ff000c9c6d`, `nv24-svc-de4c46adb0a8` y
  `nv24-svc-06e2e384f4c0` → **5/5 `generated=true`** con agua caliente/cocina/
  seguridad/limpieza. La primera midió 8151 ms en Backend pero 1101 ms dentro de GenAI
  (Gemini 1082 ms, sin reintento).
- **2026-11-27 18:46 UTC, Backend:** `9a170e8db113424692b5b64342e4dcb4` y
  `c45db7b43beb401ab5ab707f95dacf93` (`UAEH-ESTE` → plantilla); corregido en PR #24.
- **Operador desde el contenedor:** `uni-*` (revisión `0000013`, título «Cuarto
  amueblado» → `UNKNOWN_SERVICE`; corregido en #25); `uni2-*` (revisión `0000015`,
  **6/6 `generated=true`**); `q4-*` (revisión `0000018`: completo y falta
  `generated=true`; `q4-titulo` → `FOREIGN_UNIVERSITY`, corregido en el bloque 1 de
  esta entrega con `explain_match_v5`).

## Criterio 3 — Timeouts y reintentos

- GenAI: 6 s desplegados y un reintento solo ante `PROVIDER_UNAVAILABLE` (#23). Sin
  reintento ante 429, timeout, auth ni salida inválida.
- Backend: 8 s y plantilla; evidencia de los dos IDs del 2026-11-25 sin respuesta en
  8 s durante el arranque en frío >17 s.
- Circuit breaker: **responsabilidad del Backend, pendiente de confirmar**. No se
  afirma que esté implementado ni probado en su repositorio.

## Criterio 4 — Fallback seguro

`2885e2024bf847a2b6e5f3437a100b62` degradó a `PROVIDER_ERROR` y devolvió 200 con
`generated=false`; la búsqueda no se bloqueó ni se expuso detalle interno. La plantilla
nunca incluye título ni presupuesto (decisión A6 de 006).

## Criterio 5 — Runbook y rollback

- `docs/contracts/README.md` enlaza `specs/009-ci-cd/evidence.md` y
  `.github/workflows/rollback.yml` y describe: consulta de Log Analytics por
  `request_id`, prueba manual con `az containerapp exec`, subida/bajada de min-replicas
  (cada cambio crea una revisión y hay que verificar el corte de tráfico), arranque en
  frío y recomendación de calentamiento al Backend, y rotación con
  `GENAI_SERVICE_KEY_PREVIOUS`.
- Sin valores de clave en el repositorio ni en logs. La rotación se hace con la clave
  anterior declarada antes del despliegue y se retira al final.

## Seguridad y privacidad

- Sin secretos en Android: la clave de servicio vive en Container Apps y nunca se
  devuelve al cliente.
- PII mínima y filtrada antes del envío (decisión 005/D5); la plantilla usa solo datos
  estructurados (A6).
- Los logs no contienen prompts, respuestas ni cabeceras; la correlación es por
  `request_id` saneado.
- Rate limit y cuotas alineados: 429 se traduce en «sin explicación», no en error al
  usuario.

## Gates (salida real)

| Gate | Resultado |
| --- | --- |
| `ruff check .` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py scripts/export_openapi.py` | sin errores en 2 archivos |
| `pytest` (con cobertura desde `addopts`) | 1208 passed, 1 skipped, 1 warning heredado |
| Cobertura | 97.31 % (umbral 97) |
| Lock-drift local | sin deriva |
| `git diff --check` | limpio |
| Escaneo CJK/ancho completo (archivos versionados, sin `moderation_lexicon.json`) | 0 hallazgos |

Commit: `docs: close spec 010 integration with production evidence`.
