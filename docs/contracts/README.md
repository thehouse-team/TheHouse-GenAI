# Contrato GenAI para TheHouse Backend

Versión de contrato: `api/v1`. Esquema machine-readable: `docs/contracts/openapi.json`
(exportado desde `app.openapi()`; `tests/test_contracts.py` falla si difiere del esquema
vivo). Este documento complementa al JSON; en caso de duda manda el JSON.

GenAI es un servicio interno: **solo lo llama Backend**, nunca el cliente Android. El
ingreso es interno en `ca-thehouse-genai-u2` (entorno `cae-thehouse-u2`), sobre HTTPS.
GenAI no consulta propiedades, no calcula Smart Match y no recibe PII innecesaria.

## Endpoints y headers

| Endpoint | Método | Uso |
| --- | --- | --- |
| `/api/v1/generative/explain-match` | POST | Explicar un match ya calculado por Backend |
| `/api/v1/generative/parse-search` | POST | Convertir lenguaje natural en filtros permitidos |

| Header | Requerido | Regla |
| --- | --- | --- |
| `Content-Type: application/json` | sí | Cuerpo JSON; sin cuerpo → 422 |
| `X-Service-Key` | sí | Credencial de servicio. Se valida antes que el body. Nunca viaja a Android ni se registra. |
| `X-Request-ID` | no | ID de correlación saneado; se devuelve tal cual en la respuesta y en logs. Generar uno si no se envía. |

Ninguna respuesta contiene `provider_model`, prompts, cabeceras del proveedor ni
stack traces. El sobre de error es siempre `{"error":{"code","message","request_id"}}`.

## `explain-match`

Request (ejemplo válido, camelCase, campos extra prohibidos):

```json
{
  "matchScore": 87,
  "locale": "es-MX",
  "university": "UAEH-ESTE",
  "property": {
    "title": "Cuarto cerca de la universidad",
    "price": 2800,
    "currency": "MXN",
    "distanceKm": 1.2,
    "services": ["internet", "agua"]
  },
  "preferences": {
    "budgetMax": 3000,
    "currency": "MXN",
    "maxDistanceKm": 2.0,
    "essentialServices": ["internet"]
  }
}
```

Response 200 — explicación generada:

```json
{
  "explanation": "Tu coincidencia del 87% se debe a tus preferencias; el cuarto cuesta $2,800 MXN.",
  "generated": true,
  "promptVersion": "explain_match_v5"
}
```

Response 200 — degradación segura (no es un error):

```json
{
  "explanation": "Tienes una coincidencia del 87% con un cuarto de $2,800 MXN a 1.2 km.",
  "generated": false,
  "promptVersion": "explain_match_v5"
}
```

La forma es siempre exactamente `{explanation, generated, promptVersion}`. Con
`generated=false` la plantilla usa solo datos estructurados: nunca el título ni el
presupuesto. `promptVersion` es información operativa, no un hecho para el usuario.

## `parse-search`

Request:

```json
{
  "query": "Busco algo de máximo 3000 cerca de la UTTT con internet",
  "locale": "es-MX"
}
```

Response 200:

```json
{
  "filters": {
    "maxBudget": 3000,
    "currency": "MXN",
    "university": "UTTT",
    "essentialServices": ["internet"],
    "petsAllowed": null,
    "maxDistanceKm": null
  },
  "confidence": "high",
  "generated": true,
  "promptVersion": "parse_search_v1"
}
```

`currency` es `null` o `MXN`; `petsAllowed` solo `true` o `null` (una mención negativa
no se convierte en `false`). Sin evidencia, los filtros se podan; si no queda ninguno,
la respuesta es `generated=false` con `confidence="low"` y filtros vacíos. Backend
debe mapear y validar los valores, no asumir que son catálogos existentes.

## `fallback_reason`

No es un campo de la respuesta: se emite en logs estructurados y en las etiquetas
`reason` de `explain_match_fallbacks_total` / `parse_search_fallbacks_total`. Es una
lista cerrada; todos los valores terminan en 200 con `generated=false` (o filtros
vacíos y `confidence="low"`), nunca en 5xx al cliente.

| Razón | Significado operativo |
| --- | --- |
| `NO_PROVIDER` | Proveedor no configurado; Backend usa plantilla. |
| `PROVIDER_ERROR` | Fallo/timeout del proveedor tras el reintento permitido; Backend usa plantilla. |
| `INVALID_JSON` | Salida del modelo no parseable; se descarta. |
| `TOO_LONG` | Explicación fuera del límite; se descarta. |
| `MALFORMED_TEXT` | Texto pegado o corrupto; se descarta. |
| `NUMBER_NOT_IN_INPUT` | Número no presente en el contexto; se descarta. |
| `SCORE_MISMATCH` | Porcentaje distinto de `matchScore`; se descarta. |
| `UNKNOWN_SERVICE` | Servicio no recibido en el contexto (p. ej. repetir el título sin que esté en `services`); se descarta. |
| `UNMET_CLAIM` | Se afirmó cumplimiento total con un esencial que falta; se descarta. |
| `CONTEXT_ECHO` | El texto copió una marca interna del contexto (`[PRESENTE]`, `[FALTA]`, `(ninguno)`, las líneas de esenciales, `preferences.`, `property.` o `<untrusted_data>`); se descarta antes de evaluar siglas. |
| `MISSING_ESSENTIAL_CLAIMED` | El texto menciona como disponible un esencial que no está en `property.services`, sin marca de ausencia en la misma oración; se descarta. |
| `INJECTION_MARKER` | Marcador de inyección en la salida; se descarta. |
| `FOREIGN_CURRENCY` | Moneda no recibida; se descarta. |
| `FOREIGN_UNIVERSITY` | Universidad no recibida o alterada (p. ej. `UAEH`/`ESTE` en vez de `UAEH-ESTE`); se descarta. |
| `MODERATION_UNAVAILABLE` / `MODERATION_BLOCKED` / `MODERATION_REVIEW` | Moderación de salida fail-closed; nunca se publica texto sin revisar. |
| `INPUT_MODERATION_BLOCKED` / `INPUT_MODERATION_REVIEW` | Entrada rechazada por moderación sin llamar al proveedor. |
| `EMPTY_QUERY_AFTER_REDACTION` / `ALL_FILTERS_PRUNED` | Búsqueda sin evidencia utilizable. |
| `BUDGET_EXHAUSTED` | Cupo de llamadas agotado; se usa plantilla/filtros vacíos. |

## Códigos de respuesta y acción de Backend

| Código | `error.code` | Acción |
| --- | --- | --- |
| 200 | — | Éxito. Si `generated=false` (o `confidence="low"`), usar la plantilla/filtros vacíos: **no es un error de usuario**. |
| 401 | `UNAUTHORIZED` | Falta o es incorrecta `X-Service-Key`. Revisar configuración/rotación; no reintentar con la misma clave. Nunca exponer el motivo al usuario. |
| 413 | `PAYLOAD_TOO_LARGE` | Cuerpo por encima del límite. Reducir el payload (títulos, servicios, query) y reenviar. |
| 422 | `VALIDATION_ERROR` | Request inválido (campos extra, monedas dispares, `locale` fuera de `es-MX`, rangos). Corregir el request; no reintentar tal cual. |
| 429 | `TOO_MANY_REQUESTS` | Rate limit de GenAI. **Mostrar la búsqueda sin explicación, no un error de usuario**; respetar `Retry-After` antes de volver a intentar. Un 429 de Gemini se degrada a 200 `generated=false`, no se propaga como error. |
| 503 | `SERVICE_UNAVAILABLE` | Servicio no disponible en el borde. Usar plantilla/filtros vacíos y aplicar el circuit breaker del lado Backend; nunca mostrar el detalle interno. |

## Timeouts, reintentos y fallback

- GenAI: timeout real de **6 s** (`GENAI_TIMEOUT_SECONDS` desplegado) con **un** reintento
  solo ante `PROVIDER_UNAVAILABLE` (PR #23). No reintenta ante 429, timeout, auth ni
  respuesta inválida: en capa gratuita un 429 indica cuota agotada y reintentar quema
  más presupuesto.
- Backend: timeout de **8 s** y plantilla propia ante ausencia de respuesta. GenAI debe
  cortar antes que Backend.
- **Circuit breaker: responsabilidad del Backend**, pendiente de confirmar en su repo.
  No está implementado ni verificado aquí.
- Fallback seguro verificado: `2885e2024bf847a2b6e5f3437a100b62` (2026-11-25 02:37:43
  UTC) terminó en `PROVIDER_ERROR` → 200 con `generated=false`, sin bloquear la búsqueda.

## Verificación real (evidencia reportada)

No existe entorno `staging`: la verificación se hizo en **producción** (`ca-thehouse-genai-u2`,
ingreso interno, clave de servicio) con **datos sintéticos y coste $0**. No se inventan
request_id adicionales.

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
  (Gemini 1082 ms, sin reintento): el arranque en frío, no el modelo, dominó la latencia.
- **2026-11-27 18:46 UTC, Backend:** `9a170e8db113424692b5b64342e4dcb4` y
  `c45db7b43beb401ab5ab707f95dacf93` (`UAEH-ESTE` → plantilla); corregido en PR #24.
- **Operador desde el contenedor (`az containerapp exec`):** `uni-*` (revisión `0000013`,
  título «Cuarto amueblado» → `UNKNOWN_SERVICE`; corregido en #25); `uni2-*`
  (revisión `0000015`, **6/6 `generated=true`**); `q4-*` (revisión `0000018`: completo
  y falta `generated=true`; `q4-titulo` → `FOREIGN_UNIVERSITY`, corregido en el bloque 1
  de esta entrega mediante `explain_match_v5`).

Los contract tests del repo del Backend y su circuit breaker son **responsabilidad del
Backend**; aquí solo se verifica el lado GenAI (`tests/test_contracts.py`, esquema
versionado). La spec 012 (breakdown de ML) queda como mejora futura por decisión del
equipo del 2026-11-27: no se implementa ni se activa.

## Runbook y rollback

Despliegue, verificación de revisión y rollback: ver `specs/009-ci-cd/evidence.md` y
`.github/workflows/rollback.yml`. El CD es por digest, con OIDC y entorno `production`
protegido; el rollback es un `workflow_dispatch` que reactiva la imagen anterior.

Procedimiento operativo:

1. **Consultar por `request_id` en Log Analytics** (el workspace contiene también logs
   del Backend; no dar lectura al CI). Ejemplo de KQL, ajustando los nombres de columna
   al esquema real del workspace:

   ```kusto
   ContainerAppConsoleLogs_CL
   | where TimeGenerated > ago(1d)
   | where request_id_s == "<request_id>"
   | project TimeGenerated, revision_s, level_s, message_s, fallback_reason_s
   | order by TimeGenerated asc
   ```

2. **Prueba manual desde el contenedor**: `az containerapp exec --name ca-thehouse-genai-u2
   --resource-group rg-thehouse-u2` y, dentro, una llamada a `http://localhost:8000` con
   `X-Service-Key` tomada del gestor de secretos (nunca versionada ni impresa). Repetir
   con un payload sintético y comprobar `generated`, `promptVersion` y el
   `X-Request-ID` devuelto.
3. **Subir/bajar min-replicas**: `az containerapp update --min-replicas 1` para
   calentar y volver a `0` al terminar. Cada `update` crea una revisión nueva: verificar
   que la activa es la esperada y que no queda otra con tráfico antes de dar por buena
   la operación.
4. **Arranque en frío**: observado >17 s con `minReplicas=0`; la política de coste $0 se
   mantiene y Backend debe usar su plantilla de 8 s mientras tanto. Recomendación para
   Backend: una llamada de calentamiento antes de tráfico real (responsabilidad del
   Backend, no activada aquí).
5. **Rotación de la clave de servicio**: publicar la nueva en `GENAI_SERVICE_KEY` y la
   anterior en `GENAI_SERVICE_KEY_PREVIOUS` antes del despliegue, verificar que ambas
   funcionan durante la transición y retirar la anterior cuando no queden revisiones
   que la usen. Ningún valor de clave se escribe en el repositorio ni en logs.
