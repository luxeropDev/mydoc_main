# API_INTEGRATION_MATRIX.md

_Дата: 2026-12-13. Сверка кода BFF с `docs/API_CONTRACT.md` (конспект MyDoc REST API v1.1) и `MEDTECH_HACKATHON_MYDOC_FULL.md`. Официальная онлайн-документация в этом аудите не запрашивалась._

Статус «Live GET» = вызвано в этом аудите через приложение (read-only). «Mock» = только `httpx.MockTransport`.

| Endpoint | Метод | В коде | Проверен | Статус | Ограничения |
|---|---|---|---|---|---|
| `/branches`, `/branches/{id}` | GET | да | Live GET (список филиалов подгружается при входе) | PARTIALLY VERIFIED | фильтр по `allowed_branch_ids` |
| `/countries`, `/patientsources` | GET | да | Live GET (источники записи на экране подтверждения) | VERIFIED (read) | — |
| `/services`, `/servicecategories` | GET | да | Mock + регрессия утечки без `branch_id` | MOCK/PARTIAL | теперь фильтр по филиалам |
| `/bookingservices`, `/bookingstaff`, `/bookingavailability` | GET | да | Live GET | VERIFIED (read) | окна не генерируются локально |
| `/appointments` | POST | да | Mock | IMPLEMENTED, NOT VERIFIED на live | не ретраится; нужен `DEMO_PATIENT_ID` |
| `/appointments/{id}` | PATCH, DELETE | да | Mock | IMPLEMENTED, NOT VERIFIED на live | теперь обязателен `branch_id`; принадлежность записи филиалу врача не перепроверяется |
| `/journal` | GET | да | Live GET | VERIFIED (read) | пагинация курсором |
| `/patients` | GET | да | Live GET | VERIFIED (read) | телефон/ИИН маскируются BFF; ФИО и ДР отдаются врачу |
| `/patients` | POST | да | Mock | IMPLEMENTED, NOT VERIFIED | doctor-only |
| `/patient-seeing` | GET | да | не вызывался | неподтверждённая семантика | по ранним отчётам 404 на тестовом подписчике; `status=1` по указанию организаторов |
| `/worktime`, `/users`, `/positions`, `/userpositions` | GET | да | Live GET (расписание врача) | VERIFIED (read) | `branche_id` в `/users` — особенность API |
| `/paymentchecks` | GET | да | Mock | IMPLEMENTED, NOT VERIFIED | только чтение |
| `/reviews`, `/compilereviews` | GET | да | Mock | IMPLEMENTED, NOT VERIFIED | в тестовой базе рейтингов нет (по ранним отчётам) |
| `/payments`, `/payments/cancel`, `/journalpayments`, `/journaldatalog`, `/cashboxes`, `/cashboxitems`, `/cashshifts` | — | нет | — | NOT IMPLEMENTED (не нужны для сценария; платежи не имитируются) | — |
| Создание протокола в МИС | — | нет | — | **NOT SUPPORTED BY API** | протоколы локальны (`synced_to_mydoc=false`) |
| Авторизация | — | нет | — | NOT SUPPORTED BY API | demo-auth |

Обработка кодов (200/4xx/5xx/timeout/пустой/невалидный JSON) — в `response_parser.py`, покрыта существующими тестами (`test_backend.py`); отдельная проверка 409/422 на живом API не выполнялась.
