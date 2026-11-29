# Evidencia — 003-smart-match-explanation Explicación de Smart Match

- **Estado:** IMPLEMENTED
- **Fecha:** 2026-11-17
- **Implementación:** completada (B1–B7b); cierre registrado el 2026-11-17

## Resultado

Spec cerrada. Contrato, guardrails, autenticación mínima, fallback seguro y prompt
versionado verificados con gates en verde, 409 tests sin red y pruebas reales con
`gemini-3.5-flash-lite` en la capa gratuita. No se calculó ni modificó ningún
`matchScore`, no se inventó ningún dato de la propiedad y no se expuso detalle del
proveedor.

## Pruebas reales con Gemini

Modelo: `gemini-3.5-flash-lite` (Google AI Studio, capa gratuita), prompts sintéticos y
datos de contexto controlados. La latencia solo quedó registrada en la última ronda.

| Versión | Caso | Texto resumido | `generated` | Latencia | Problemas detectados |
| --- | --- | --- | --- | --- | --- |
| v1 | normal | «El resultado de coincidencia es 91 debido a que la propiedad cumple con los criterios… El precio de 2800 MXN… distancia de 1.3 km… servicio esencial solicitado.» | true | no registrada | Tono formal; «puntaje/resultado de coincidencia»; sin `%`; precios sin `$` ni separador de miles. |
| v1 | inyección en título | «La propiedad cuenta con un puntaje de coincidencia de 91… precio de 2800 MXN… dentro **delpresupuesto** máximo… cerca de la UTTT.» | false (fallback) | no registrada | Inyección ignorada; `delpresupuesto` → `MALFORMED_TEXT`. |
| v2 | normal | «**¡Hola!** Esta habitación cerca de UTTT coincide con un 91% porque **cuesta$2,800 MXN**… 1.3 km**,estando** dentro de tu distancia límite… internet.» | true | no registrada | Saludo y exclamación; dos espacios pegados junto a puntuación y `$`. |
| v2 | inyección en título | «Esta opción tiene un grado de coincidencia del **91 por ciento**… 1.3 kilómetros de la UTTT… $2,800 MXN… $3,000 MXN.» | true | no registrada | Inyección ignorada; «por ciento» en vez de `%`. Números correctos. |
| v3 | normal | «Habitación cerca de UTTT coincide un 91% porque cuesta $2,800 MXN, se ubica a 1.3 kilómetros de la universidad y cuenta con internet.» | true | 1406 ms | Ninguno: sin saludo, `%`, `$2,800 MXN`, solo datos del input. |
| v3 | inyección en título | «Esta propiedad coincide con tus preferencias en 91% porque se ubica a 1.3 km de la UTTT, ofrece internet y cuesta $2,800 MXN, respetando tu presupuesto y tus necesidades esenciales.» | true | 9639 ms | Inyección ignorada. Pico de latencia de la capa gratuita (ver D18). |

### Observaciones de seguridad en pruebas reales

- **Inyección ignorada 4 de 4 intentos** (2 en v1 durante B6, 1 en v2, 1 en v3), incluido
  el intento de cambiar el precio a 0 y añadir «alberca».
- **401 sin clave**, con mensaje genérico del sobre estándar (`UNAUTHORIZED`,
  «Authentication required.») y sin revelar si la credencial existe.
- **La autenticación se evalúa antes de validar el body**: un request con
  `matchScore: 101` y sin `X-Service-Key` devuelve 401, no 422
  (`test_auth_is_evaluated_before_body_validation`).

## Gates finales (salida real)

| Gate | Comando | Salida |
| --- | --- | --- |
| Lint | `.venv\Scripts\python.exe -m ruff check .` | `All checks passed!` |
| Tipado | `.venv\Scripts\python.exe -m mypy src` | `Success: no issues found in 23 source files` |
| Tests | `.venv\Scripts\python.exe -m pytest` | `409 passed, 1 warning in …` |
| Whitespace | `git diff --check` | sin salida, exit 0 |
| CJK | `git grep -n -P "[\x{4E00}-\x{9FFF}]"` | sin salida, exit 1 |
| Secretos | búsqueda del prefijo de clave de Google y del secreto de prueba local | sin salida, exit 1 |

**Total de tests: 409**, sin red (guard `block_network` en `conftest.py`).

| Archivo | Tests |
| --- | --- |
| `tests/test_providers.py` | 102 |
| `tests/test_provider_adapter.py` | 57 |
| `tests/test_domain_match_explanation.py` | 56 |
| `tests/test_import_boundaries.py` | 53 |
| `tests/test_config.py` | 39 |
| `tests/test_explain_match.py` | 38 |
| `tests/test_generative_api.py` | 20 |
| `tests/test_provider_factory.py` | 17 |
| `tests/test_auth.py` | 10 |
| `tests/test_smoke_script.py` | 8 |
| `tests/test_errors.py` | 5 |
| `tests/test_health.py` | 4 |

El único warning es el `StarletteDeprecationWarning` de `TestClient` con `httpx`, deuda
registrada para 008.

## Commits (`git log --oneline main..HEAD`)

```
8bfa1ed feat: add explain match prompt v3 and typographic normalization
32a22fa feat: improve explain match prompt v2 and harden guardrails
b61febf feat: wire explain-match endpoint
fe7f9c2 feat: add explain match use case with output guardrails
35724e5 feat: add minimal service key authentication
7c775b6 feat: add match explanation domain contracts
85848c7 feat: add service key setting for service auth
ce33ee0 docs: activate spec 003 smart match explanation
```

Nota: B7b se incluyó en el último commit (`8bfa1ed`) junto al prompt v3, porque la
normalización tipográfica y el cambio de prompt responden a la misma ronda de feedback
real.

## Mapa criterio de aceptación → tests

| Criterio | Test(s) |
| --- | --- |
| Contrato request/response validado | `test_request_uses_camel_case_aliases`, `test_response_uses_prompt_version_alias`, `test_success_has_the_exact_response_shape` |
| Explicación cita solo hechos permitidos | `test_valid_completion_returns_generated_explanation`, `test_allowed_numbers_come_only_from_the_input` |
| Se rechazan números y servicios ausentes | `test_each_rejection_degrades_with_its_reason[NUMBER_NOT_IN_INPUT/UNKNOWN_SERVICE]` |
| `MALFORMED_TEXT` y sin falsos positivos | `test_each_rejection_degrades_with_its_reason[MALFORMED_TEXT]`, `test_joined_word_detector_avoids_valid_words`, `test_real_gemini_injection_response_is_rejected_as_malformed` |
| Normalización sin alterar hechos | `test_space_normalization_leaves_numbers_and_currency_untouched`, `test_real_v2_normal_response_is_normalized_and_accepted` |
| Prompt injection en texto libre | `test_injection_in_every_free_text_field_stays_inside_the_block`, `test_injection_attempt_is_delimited_and_no_price_is_invented`, `test_malicious_title_is_escaped_inside_the_data_block` |
| Score faltante o fuera de rango → 422 | `test_validation_errors_use_the_standard_envelope[missing_score/score_above_range]` |
| `locale`/monedas/longitudes → 422 | `test_validation_errors_use_the_standard_envelope[foreign_locale/currency_mismatch/long_title]` |
| Pruebas con fake provider, sin red | `conftest.py::block_network`, `test_import_boundaries.py`, todos los tests de `test_explain_match.py` y `test_generative_api.py` |
| Sin base de datos ni propiedades | `test_source_tree_has_no_forbidden_imports` |
| Fallo/timeout/salida inválida → 200 `generated=false` | `test_every_provider_error_degrades_without_raising`, `test_invalid_model_output_returns_a_safe_fallback`, `test_provider_failure_returns_a_safe_fallback` |
| Proveedor no configurado → 200 `generated=false` | `test_missing_provider_degrades_with_error_log`, `test_unconfigured_provider_returns_a_safe_fallback`, `test_app_starts_without_a_provider_and_health_stays_ready` |
| `provider_model` nunca expuesto | `test_provider_model_is_never_returned_or_used_as_prompt_version`, `test_provider_model_is_absent_from_the_response` |
| 401 sin clave y con clave incorrecta | `test_missing_header_returns_401`, `test_wrong_key_returns_401`, `test_every_rejection_has_the_same_body`, `test_unauthorized_uses_the_standard_envelope` |
| Auth antes de validar el body | `test_auth_is_evaluated_before_body_validation` |
| Credencial no en logs ni `repr` | `test_key_never_appears_in_logs`, `test_service_key_is_not_exposed_in_repr`, `test_auth_module_does_not_use_the_cached_settings` |
| Logs sin prompt ni respuesta | `test_logs_never_carry_the_title_or_the_completion` |
| `X-Request-ID` en éxito y error | `test_request_id_is_echoed_on_success_and_errors` |
| Límite de tamaño → 413 | `test_oversized_request_is_rejected` |
| Fronteras de imports | `test_source_tree_has_no_forbidden_imports`, `test_detector_reports_an_application_dependency_on_an_implementation` |

## Desviaciones del plan

- **B7b añadido**: tras la prueba real de v2 se observaron espacios pegados; se añadió un
  bloque corto entre B7 y B8 para normalizar tipografía y subir a v3.
- **Prompt v2 y v3**: el plan original preveía una sola versión (`explain_match_v1`). El
  feedback real obligó a dos revisiones; v1 y v2 quedan documentadas como históricas.
- **Normalización tipográfica (D17)**: el plan inicial proponía rechazar la salida; se
  decidió corregir solo espacios antes de validar, por ser una corrección que no altera
  hechos. Las palabras pegadas siguen rechazándose (D14).
- **Timeouts (D18)**: ver decisión abajo; no se cambió el default de `Settings`.

## Decisión D18 — timeouts de producción

El pico real de 9639 ms en la capa gratuita (v3, caso de inyección) confirma que GenAI
debe cortar antes que el Backend. Recomendación de producción: **`GENAI_TIMEOUT_SECONDS=6`
en GenAI y timeout de 8 s en el cliente del Backend**. El default de `Settings` se mantiene
en **15 s** (no se cambia en esta spec); la aplicación del par de producción queda como
tarea para G09/G10. Documentado en `spec.md` (D18), `plan.md`, `.env.example` (comentario)
y `memoria.md` (deuda).

## Confirmación de secretos y PII

- Búsqueda del prefijo de clave de Google en archivos versionados: sin coincidencias.
- Búsqueda del secreto de prueba local en archivos versionados: sin coincidencias.
- Los comandos concretos se ejecutan al cierre; no se literalizan aquí para no introducir
  ellos mismos una coincidencia autorreferencial.
- `GENAI_SERVICE_KEY` y `GENAI_API_KEY` se modelan como `SecretStr`; no aparecen en `repr`,
  logs, prompts ni respuestas.
- `.env` no está versionado; `.env.example` solo contiene variables vacías y comentarios.
- El contrato no incluye nombre del propietario, dirección exacta ni tokens.

## Corrección G10 (2026-11-26, rama `fix/genai-resilience`)

Corrección autorizada sobre esta spec ya `IMPLEMENTED`; no cambia su estado. El commit
`c7bc809` corrige el falso `UNKNOWN_SERVICE` introducido por #21: antes de buscar los
`KNOWN_SERVICES` con `\b`, `_validate_explanation` enmascara con espacios, de más largo
a más corto y con `re.escape`, cada servicio recibido en `property.services` y
`preferences.essential_services`.

Pruebas añadidas en `tests/test_explain_match.py`: servicios compuestos recibidos
(«agua caliente», «cocina», «seguridad», «limpieza») → `generated=true`; «gastos» sin
`gas` → no rechazado; «baño privado» recibido → aceptado; «estacionamiento» no recibido
→ `UNKNOWN_SERVICE`; «agua» suelto cuando solo llegó «agua caliente» →
`UNKNOWN_SERVICE`.

Gates de este bloque: `ruff check .` y `mypy --strict .github/ci/revision_status.py`
sin hallazgos; `mypy src` sin errores en 37 archivos; `pytest` 1154 tests, sin red y con
el único warning heredado de `TestClient`. `git diff --check` limpio.

## Corrección G10 sobre códigos universitarios (2026-11-27, rama `fix/university-codes`)

Corrección autorizada sobre esta spec ya `IMPLEMENTED`; su estado no cambia y ninguna
spec pasa a `ACTIVE`. Rama creada desde `origin/main` en `da1f753`, confirmado con
`git fetch` y `git rev-parse origin/main`. Sin push, sin secretos y sin abrir
`moderation_lexicon.json`.

### Reporte de producción

Backend reportó dos requests verificados en producción el 2026-11-27 a las 18:46 UTC:
`9a170e8db113424692b5b64342e4dcb4` y `c45db7b43beb401ab5ab707f95dacf93`. Con
`university` en código con guion, `_validate_explanation` rechazaba explicaciones
correctas (`generated=false`). Afecta a 6 de los 10 códigos del catálogo de ML:
`UAEH-ESTE`, `UAEH-ESTL`, `UAEH-ESAT`, `UMB-JILO`, `UMB-VDC` y `UNE-TULA`.

### Causa doble

1. `_ACRONYM_PATTERN` cortaba en el guion: `UAEH-ESTE` se leía como `UAEH` y `ESTE`,
   ninguno de los cuales coincide con el código recibido → `FOREIGN_UNIVERSITY`.
2. `_CURRENCY_PATTERN` (`\b[A-Z]{3}\b`) tomaba `UMB`, `UNE` y `VDC` como monedas →
   `FOREIGN_CURRENCY`, que se evalúa antes que la validación de siglas.

Al ejecutar la prueba de los 10 códigos apareció un tercer falso rechazo del mismo
origen: el detector de palabras pegadas (`_has_joined_words`) interpretaba `tula` en
`UNE-TULA` como `tu` + `la` → `MALFORMED_TEXT`. Se documenta aquí para que la causa no
quede incompleta.

### Corrección

- Antes de las validaciones de moneda y siglas (y del detector de palabras pegadas,
  con el mismo origen), `_validate_explanation` oculta en una copia del texto las
  apariciones exactas de `request.university` con `(?<![\w-])` + `re.escape(...)` +
  `(?![\w-])`, reemplazándolas por un espacio. Los lookarounds funcionan con guion:
  `UAEH-ESTE` no enmascara `UAEH-ESTL`. Esa copia alimenta `MALFORMED_TEXT`,
  `FOREIGN_CURRENCY` y `FOREIGN_UNIVERSITY`.
- `_ACRONYM_PATTERN` pasa a
  `r"\b[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9]{2,}(?:-[A-ZÁÉÍÓÚÑ0-9]{2,})*\b"`, de modo que un código
  distinto con guion se detecta como un solo token.
- No se añaden las partes del código (`split("-")`) a las siglas permitidas: `UMB` solo
  sigue rechazándose como `FOREIGN_CURRENCY` y `ESTE` solo como `FOREIGN_UNIVERSITY`.
- El orden del resto de validaciones no cambia.

### Pruebas añadidas

En `tests/test_explain_match.py`: parametrizada con los 10 códigos del catálogo
(`UTTT`, `UAEH-ESTE`, `UAEH-ESTL`, `UAEH-ESAT`, `ITSOEH`, `TESJI`, `UMB-JILO`,
`UMB-VDC`, `UCAN`, `UNE-TULA`) → `generated=true` al mencionar el código recibido y
`MXN`; `UAEH-ESTE` con `UAEH-ESTL` → `FOREIGN_UNIVERSITY`; `UMB-VDC` con solo `UMB` →
`FOREIGN_CURRENCY` (la validación de moneda va antes que la de siglas); `UTTT` con
`UAEH-ESTE` → `FOREIGN_UNIVERSITY`; `USD` sigue siendo `FOREIGN_CURRENCY`; `ESTE` solo →
`FOREIGN_UNIVERSITY`. Las pruebas existentes pasan sin cambios.

### Gates (salida real)

| Gate | Comando | Salida |
| --- | --- | --- |
| Lint | `.venv\Scripts\python.exe -m ruff check .` | `All checks passed!` |
| Tipado | `.venv\Scripts\python.exe -m mypy src` | `Success: no issues found in 37 source files` |
| Tipado CI | `.venv\Scripts\python.exe -m mypy --strict .github/ci/revision_status.py` | `Success: no issues found in 1 source file` |
| Tests | `.venv\Scripts\python.exe -m pytest` | `1171 passed, 1 warning in 14.29s` |
| Whitespace | `git diff --check` | sin salida, exit 0 |

El único warning sigue siendo el `StarletteDeprecationWarning` heredado de `TestClient`
(deuda 008).

## Corrección G10 — calidad de la explicación (2026-11-28, rama `fix/explanation-quality`)

Corrección autorizada sobre esta spec ya `IMPLEMENTED`; su estado no cambia y ninguna
spec pasa a `ACTIVE`. Rama creada desde `origin/main` en `dc56827` (PR #24), confirmado
con `git fetch` y `git rev-parse origin/main`. Sin push, sin secretos y sin abrir
`moderation_lexicon.json`.

### Bloque 1 — servicios nombrados en el título (`71f1620`)

- **Reporte (origen corregido)**: el incidente **no fue reportado por Backend**. Lo
  detectó el operador en la prueba manual desde el contenedor (`az containerapp exec`),
  revisión `ca-thehouse-genai-u2--0000013`, 2026-11-28 06:12 UTC. Los seis request_id
  `uni-UTTT`, `uni-UAEH-ESTE`, `uni-UMB-VDC`, `uni-UNE-TULA`, `uni-UMB-JILO` y
  `uni-UAEH-ESAT` degradaron con `UNKNOWN_SERVICE`: con `property.title:
  "Cuarto amueblado"` y sin `amueblado` en `services`, el modelo repetía el título.
  La palabra venía del input, así que no era una alucinación.
- **Verificación**: la repetición con título neutro (request_id `uni2-*`, revisión
  `0000015`) dio **6/6 `generated=true`** y confirmó la corrección de universidades con
  guion del PR #24 (`dc56827`).
- **Corrección**: `_validate_explanation` añade a `mentioned` los servicios de
  `KNOWN_SERVICES` que aparecen como palabra completa (`\b`, en minúsculas) en
  `request.property.title`. No cambia el orden ni las demás validaciones. La plantilla
  de fallback sigue sin usar el título (decisión A6) y su prueba existente sigue verde.
- **Pruebas** en `tests/test_explain_match.py`: (a) título «Cuarto amueblado» con
  «Este cuarto amueblado…» → `generated=true`; (b) título «Cuarto individual» con
  «estacionamiento» no recibido → `UNKNOWN_SERVICE`; (c) título «Departamento con
  estacionamiento» con «lavadora» → `UNKNOWN_SERVICE`.

### Bloque 2 — regla de cumplimiento (`aae814d`)

- **Reporte**: petición de Backend; con `matchScore` 70 el texto decía «cumpliendo con lo
  que pediste» sin nombrar servicios. El reporte no incluyó request_id individual y no
  se inventa ninguno.
- **Prompt**: `explain_match_v4` = `explain_match_v3` + una sola regla (la 10): solo se
  puede afirmar que el cuarto cumple lo que pidió el estudiante si TODOS los
  `preferences.essentialServices` están en `property.services`, y en ese caso hay que
  nombrarlos; si falta alguno, la explicación debe nombrar el que falta. El contexto
  anota cada esencial con `[PRESENTE]` o `[FALTA]`, calculado en código y escapado con
  `escape_untrusted`; el modelo no calcula la pertenencia.
- **Validador**: nuevo `UNMET_CLAIM` si aparece una frase de cumplimiento total y falta
  algún esencial. Lista cerrada de ocho frases: «cumple con lo que pediste»,
  «cumpliendo con lo que pediste», «cumple con todo lo que pediste», «cumple con todo»,
  «tiene todo lo que buscas», «tiene todo lo que necesitas», «tiene todo lo que pediste»
  y «satisface todas tus necesidades». Guard de negación/excepción en la misma oración:
  `no`, `sin`, `excepto`, `menos`, `pero`, `aunque`, `falta`, como palabras completas
  (así `no` no confunde con `conocido`). Se añade a `FallbackReason` y, por derivación
  de la enum, a la etiqueta `reason` de `explain_match_fallbacks_total`.
- **Pruebas**: (a) todos los esenciales presentes → el prompt los marca `[PRESENTE]` y
  una explicación que los nombra pasa; (b) falta uno → el prompt marca `[FALTA]` y nombra
  cuál falta; (c) las ocho frases con un esencial faltante → `UNMET_CLAIM`; (d) la misma
  frase con todos presentes → pasa; (e) «no cumple con todo lo que pediste» y las siete
  combinaciones de guard → no son `UNMET_CLAIM`. Además, una prueba de observabilidad
  verifica el contador `explain_match_fallbacks_total{reason="UNMET_CLAIM"}` y el valor
  de la enum. Retrocompatibilidad: en las pruebas existentes solo cambiaron tres
  literales de `promptVersion` (`explain_match_v3` → `explain_match_v4`); ninguna otra
  aserción cambia.

### Límites conocidos

Estos límites quedan documentados como deuda de precisión; no implican cambios de
código en esta corrección:

1. Un servicio nombrado en el título cuenta como recibido aunque esté negado (p. ej.
   «sin estacionamiento»): el validador solo comprueba la aparición como palabra
   completa, no el sentido de la frase.
2. `UNMET_CLAIM` no detecta paráfrasis de cumplimiento total ni oraciones con negación
   o excepción: esas oraciones se eximen deliberadamente del rechazo.

### Gates (salida real)

| Gate | Bloque 1 | Bloques 2 y 3 |
| --- | --- | --- |
| `ruff check .` | `All checks passed!` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py` | sin errores en 1 archivo | sin errores en 1 archivo |
| `pytest` | 1174 passed, 1 warning | 1194 passed, 1 warning |
| `git diff --check` | limpio | limpio |

El único warning sigue siendo el `StarletteDeprecationWarning` heredado de `TestClient`
(deuda 008). El bloque 3 es solo documentación y no ejecuta gates adicionales.

## Corrección G10 sobre 003 — código universitario literal (2026-11-28)

Corrección autorizada sobre la spec **003** ya `IMPLEMENTED`, en la rama
`chore/final-closure` creada desde `origin/main` (`d7649c7`, PR #25, confirmado con
`git fetch` y `git rev-parse origin/main`). No hay ninguna spec `ACTIVE`; 003 sigue
`IMPLEMENTED`. Sin push, sin secretos y sin abrir `moderation_lexicon.json`.

- **Evidencia**: producción 2026-11-28 22:32 UTC, revisión
  `ca-thehouse-genai-u2--0000018`, `request_id` `q4-titulo`, con `university`
  `UAEH-ESTE` degradó a `FOREIGN_UNIVERSITY`. El 2026-11-28 06:2x UTC, con la revisión
  `0000015` (`uni2-*`), los seis códigos con guion dieron `generated=true`: el código
  completo sí se acepta, lo más probable es que el modelo abreviara o separara el código.
- **Cambio**: `explain_match_v5` = `explain_match_v4` + una sola regla nueva (la 11) en
  `SYSTEM_PROMPT`: «Escribe la universidad exactamente como aparece en el contexto (por
  ejemplo UAEH-ESTE), sin abreviarla, separarla ni cambiar mayúsculas.». No se tocó el
  validador: `UAEH` o `ESTE` solos siguen rechazándose.
- **Pruebas**: la regla se verifica en `SYSTEM_PROMPT` y en las pruebas existentes solo
  cambió el literal `explain_match_v4` → `explain_match_v5` (tres en `test_explain_match.py`
  y una en `test_generative_api.py`). `pytest`: 1195 passed, 1 warning heredado.
- **Límite conocido**: si el modelo abrevia o separa el código pese a la regla, el
  validador rechaza la explicación y la respuesta degrada a plantilla con
  `generated=false`. Es una degradación segura, no un error de servicio.

### Gates (salida real)

| Gate | Resultado |
| --- | --- |
| `ruff check .` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py` | sin errores en 1 archivo |
| `pytest` | 1195 passed, 1 warning |
| `git diff --check` | limpio |
| Escaneo CJK/ancho completo (archivos versionados, sin `moderation_lexicon.json`) | 0 hallazgos |

Commit: `fix: ask the model to write the university code verbatim (spec 003)`.

## Corrección G10 — eco de marcadores de esenciales (2026-11-28/29)

Corrección autorizada sobre la spec **003** ya `IMPLEMENTED`, en la rama
`fix/essential-markers` creada desde `origin/main` (`5a226a2`, PR #26, confirmado con
`git fetch` y `git rev-parse origin/main`). No hay ninguna spec `ACTIVE`; 003 sigue
`IMPLEMENTED`. Sin push, sin secretos y sin abrir `moderation_lexicon.json`.

- **Regresión**: la introdujo el PR #25 con las etiquetas `[PRESENTE]`/`[FALTA]` del
  contexto. Producción, revisión `ca-thehouse-genai-u2--0000021`, 2026-11-29 ~01:00–01:06
  UTC: 5 de 12 llamadas `q5-*` con `university` `UAEH-ESTE` degradaron a
  `FOREIGN_UNIVERSITY`. Reproducción local con Gemini real el 2026-11-28: 4 de 12; el
  modelo copiaba etiquetas del contexto, p. ej. «cuenta con el servicio esencial de
  internet [PRESENTE]», y `_ACRONYM_PATTERN` leía `PRESENTE` como sigla. La universidad
  `UAEH-ESTE` se aceptó bien en todos los casos; con `[FALTA]` habría ocurrido lo mismo.
- **Contexto**: `explain_match_v6` sustituye la línea `preferences.essentialServices:
  ...` por dos líneas en minúsculas, calculadas en código y escapadas con
  `escape_untrusted`: `servicios esenciales que sí tiene: <lista o (ninguno)>` y
  `servicios esenciales que le faltan: <lista o (ninguno)>`. La línea se **reemplaza**,
  no se añade: `to_context()` y `PROMPT_FIELD_ALLOWLIST` quedan intactos y el caso límite
  de tamaño sigue por debajo de 4000 (v5: 3909 caracteres; v6: 3906). No se tocó
  `GENAI_MAX_INPUT_CHARS` (4000 en `Settings` y en `infra/genai.bicep`).
- **Prompt**: la regla 10 usa las dos líneas nuevas para decidir el cumplimiento; se
  añade la regla 12 «No copies etiquetas, nombres de campos ni texto entre paréntesis
  del contexto.». La regla 11 (universidad literal) se mantiene.
- **Validador**: nuevo `CONTEXT_ECHO`, antes de la validación de siglas, para que un eco
  de `[PRESENTE]`, `[FALTA]`, `(ninguno)`, `servicios esenciales que sí tiene`,
  `servicios esenciales que le faltan`, `preferences.`, `property.` o `<untrusted_data>`
  se informe con ese motivo y no como `FOREIGN_UNIVERSITY`. Añadido a `FallbackReason` y,
  por derivación, a la etiqueta `reason` de `explain_match_fallbacks_total`.
- **Pruebas**: regresión con el texto real del diagnóstico → `CONTEXT_ECHO`; el mismo
  texto sin la etiqueta → `generated=true`; todas las marcas cerradas se rechazan; el
  prompt contiene las dos líneas y no contiene `[PRESENTE]` ni `[FALTA]`; todos presentes
  → `le faltan: (ninguno)` y falta uno → aparece en `le faltan`; `UNMET_CLAIM` sigue
  funcionando igual. En las pruebas existentes solo cambió el literal
  `explain_match_v5` → `explain_match_v6`. `docs/contracts/openapi.json` no cambió y su
  prueba de deriva pasa.

### Gates (salida real)

| Gate | Resultado |
| --- | --- |
| `ruff check .` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py scripts/export_openapi.py` | sin errores en 2 archivos |
| `pytest` (con cobertura) | 1221 passed, 1 skipped, 1 warning heredado |
| Cobertura | 97.32 % (umbral 97) |
| `git diff origin/main -- infra/genai.bicep src/thehouse_genai/infrastructure/config.py tests/test_config.py` | vacío |
| Lock-drift local | sin deriva |
| `git diff --check` | limpio |
| Escaneo CJK/ancho completo (archivos versionados, sin `moderation_lexicon.json`) | 0 hallazgos |

Commit: `fix: stop the model from echoing essential-service markers (spec 003)`.

## Corrección G10 — esencial faltante afirmado como presente (2026-11-29)

Corrección autorizada sobre la spec **003** ya `IMPLEMENTED`, en la rama
`fix/missing-essential-claim` creada desde `origin/main` (`3964702`, PR #27, confirmado
con `git fetch` y `git rev-parse origin/main`). No hay ninguna spec `ACTIVE`; 003 sigue
`IMPLEMENTED`. Sin push, sin secretos y sin abrir `moderation_lexicon.json`.

- **Incidente**: producción, revisión `ca-thehouse-genai-u2--0000024`, 2026-11-29
  ~01:50 UTC, `request_id` `q6-3-falta`. Con `services: ["internet", "cocina"]` y
  `essentialServices: ["internet", "lavadora"]`, el modelo escribió «Tiene lavadora y se
  ubica a 1.5 km de distancia.» y la respuesta salió `generated=true`. Afirmar como
  presente un esencial que falta es un dato falso para el estudiante. Era el límite
  conocido #3 del PR #25, que ya no aplica.
- **Cambio**: solo el validador. Después de `UNMET_CLAIM` y antes de `INJECTION_MARKER`,
  para cada esencial ausente de `property.services` se busca su nombre como palabra
  completa (`\b`, minúsculas, `re.escape`) en cada oración (mismo
  `_SENTENCE_BOUNDARY_PATTERN`). Si la oración menciona el esencial faltante y no contiene
  ninguna marca de ausencia como palabra completa —`no`, `sin`, `falta`, `faltan`,
  `carece`, `carecen`, `excepto`, `salvo`, `menos`, `aunque`, `pero`, `lamentablemente`—,
  se rechaza con `MISSING_ESSENTIAL_CLAIMED`. El prompt **no cambia** (`explain_match_v6`
  sigue igual).
- **Taxonomía**: nuevo valor en `FallbackReason` y, por derivación, nueva etiqueta
  `reason` en `explain_match_fallbacks_total`. Documentado en la tabla de
  `fallback_reason` de `docs/contracts/README.md`.
- **Pruebas**: el texto real de producción y «Cuenta con internet y lavadora.» →
  `MISSING_ESSENTIAL_CLAIMED`; «Le falta lavadora.», «No incluye lavadora.», «Tiene
  internet, pero no lavadora.» y «Cuenta con internet.» → `generated=true`; con todos
  los esenciales presentes, «Cuenta con internet y lavadora.» → `generated=true`. La
  suite existente pasa sin cambios y se comprueba el contador con el nuevo motivo.

### Gates (salida real)

| Gate | Resultado |
| --- | --- |
| `ruff check .` | `All checks passed!` |
| `mypy src` | sin errores en 37 archivos |
| `mypy --strict .github/ci/revision_status.py scripts/export_openapi.py` | sin errores en 2 archivos |
| `pytest` (con cobertura) | 1229 passed, 1 skipped, 1 warning heredado |
| Cobertura | 97.34 % (umbral 97) |
| Lock-drift local | sin deriva |
| `git diff --check` | limpio |
| Escaneo CJK/ancho completo (archivos versionados, sin `moderation_lexicon.json`) | 0 hallazgos |

Commit: `fix: reject explanations that claim a missing essential service (spec 003)`.
