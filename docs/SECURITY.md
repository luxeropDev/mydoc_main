# SECURITY.md — модель безопасности MyDoc Connected Care

_Дата последней проверки: 2026-12-13 (финальная реализация, ветка `main`)._

## 1. Режимы конфигурации (`APP_ENV`)

| Параметр | development | demo (хакатон) | production |
|---|---|---|---|
| Значение `APP_ENV` | `development`/`dev`/`local` | `demo`/`hackathon` | `production`; **любое неизвестное значение = production (fail-closed)** |
| Demo-авторизация | вкл. (авто) | вкл. (авто) | **всегда выкл.**; `DEMO_AUTH_ENABLED=true` → отказ запуска |
| `quick_demo` (вход без пароля) | вкл., если `DEMO_QUICK_LOGIN_ENABLED=true` | то же | **невозможен** |
| Известные demo-пароли | допустимы (локально) | допустимы; задавайте свои в `.env` | недоступны (demo выкл.), SESSION_SECRET не может их содержать |
| Нет `SESSION_SECRET` | эфемерный ключ процесса + warning | то же | **отказ запуска** |
| Wildcard CORS | допустим | допустим | **отказ запуска** |
| `/docs`, `/redoc`, `/openapi.json` | вкл. (`API_DOCS_ENABLED`) | вкл. | **выкл.** |
| `/auth/demo-hints` | вкл. | вкл. | 404 |
| Bind по умолчанию | `127.0.0.1` | `127.0.0.1` (для Waydroid — `adb reverse`, см. DEPLOYMENT.md) | задаётся оператором |
| Логирование | JSON, маскирование ПДн | то же | то же |

> В production сейчас **нет рабочего способа входа**: официальный API авторизации MyDoc v1.1 отсутствует. Это осознанное безопасное состояние, а не готовность к production.

## 2. Что реализовано (проверено автотестами `backend/tests/test_security_regression.py`)
- Подписанные HMAC-SHA256 сессионные токены, `exp`, `jti`; отзыв по SHA-256-хешу в SQLite, переживает перезапуск.
- Роль и `patient_id`/`doctor_id`/`allowed_branch_ids` берутся только из подписанного токена; клиент не может их задать.
- Fail-closed проверки филиалов и принадлежности пациента на всех маршрутах; `DELETE/PATCH /appointments/{id}` теперь **требуют `branch_id`**; `/services` и `/service-categories` без `branch_id` фильтруются по разрешённым филиалам.
- Единообразный ответ 401 для «неизвестный телефон / неверный пароль / пустой пароль / quick_demo отключён» (нет oracle перебора аккаунтов); блокировка 429 после `LOGIN_MAX_FAILURES` (по умолчанию 5) на пару IP+телефон на `LOGIN_LOCKOUT_SEC`.
- Опциональный белый список филиалов на роль (`DEMO_*_BRANCH_IDS`) — только сужает список подписчика.
- `X-Request-ID` (валидируется/генерируется), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`.
- `/health` не раскрывает интервалы rate limit; показывает фактическое состояние demo.
- MyDoc API token живёт только в backend; mobile его не содержит (в `mobile/` нет `MYDOC_API_TOKEN`). POST/PATCH/DELETE к MyDoc не ретраятся.
- Локальная SQLite: каталог `backend/data` 0700, файлы 0600, каталог исключён из Git (`.gitignore`), закреплённый ранее в индексе `mydoc_local.db` **убран из индекса** (файл на диске не удалялся; история Git не менялась).

## 3. Известные ограничения (честно)
- **Модель филиалов врача.** MyDoc v1.1 не отдаёт привязку «авторизованный врач ↔ филиал» (нет auth API). `allowed_branch_ids` = филиалы подписчика, суженные `DEMO_*_BRANCH_IDS`. Это ограничение демо-режима, а не персональные права.
- **Врач ↔ пациент.** Врач видит пациентов любого своего разрешённого филиала (в API нет связи «лечащий врач»).
- **Rate limiting.** `SerializedRateLimiter` и `LoginThrottle` — внутрипроцессные (один worker). При нескольких workers/инстансах лимиты не общие; интерфейс готов к замене на общее хранилище.
- Сессия — stateless токен 24 ч без refresh; отзыв «всех сессий пользователя» и лимит активных сессий **не реализованы**.
- В `mydoc_client` нет ограничения размера ответа (**низкий риск**, base URL фиксирован конфигом, редиректы httpx не следуются).
- Idempotency-Key записи, AI rate limit — внутрипроцессные (как и прочие лимиты).
- Старые `.json` в `backend/data` (legacy-миграция) могут содержать записи Smart Visit/протоколов — файл не удалён автоматически; нужен план очистки (см. KNOWN_LIMITATIONS.md).
- SQLite не шифруется (at-rest encryption — вне объёма).

## 4. Добавлено в финальной реализации (2026-12-13)
| Мера | Где | Тест |
|---|---|---|
| **IDOR врача закрыт:** `PATCH/DELETE /appointments/{id}` для обеих ролей ищут запись через `GET /journal?id=…&branch_id=…` и требуют совпадения филиала (из allowlist токена) и, для пациента, `patient_id`; иначе 403 без мутирующего запроса | `api/v1/mydoc.py::_assert_appointment_access` | `test_doctor_cannot_cancel_or_reschedule_appointment_of_foreign_branch`, `test_patient_cannot_cancel_foreign_appointment` |
| Защита от дублей записи: `Idempotency-Key` (повтор → исходный результат, параллельный → 409) | `api/v1/mydoc.py` | `test_booking_idempotency_*`, `test_failed_booking_can_be_retried_with_same_key` |
| Успех записи показывается только при `id` от MyDoc; `token` записи не передаётся в приложение | `_validated_created_appointment` | `test_booking_without_confirmed_id_is_not_reported_as_success` |
| Привязка пациента к карте MyDoc с проверкой телефона, fail-closed при неоднозначности | `services/auth_service.py` | `test_patient_binding_on_login[*]` |
| Протоколы: пациент видит только `completed_local`; врач с `doctor_id` пишет только от своего имени и правит только свои | `api/v1/protocols.py` | `test_protocol_lifecycle_*`, `test_bound_doctor_identity_is_enforced_on_protocols` |
| Локальные разделы: филиал обязателен и из allowlist, пациент — только свои, финансы — только пациенту, файл медиа — владельцу, имя файла на сервере не раскрывается, path traversal исключён | `api/v1/records.py`, `local_records_service.py` | `test_records_access_control` |
| Синтетика `DEMO` только для официального тестового пациента | `ensure_seed` | `test_synthetic_records_only_for_official_test_patient` |
| AI: только врач; ключ только в backend; ИИН/телефон во входе → 422; лимит длины входа/выхода; таймаут; rate limit; ответы/заметки не логируются; ошибки провайдера без тела ответа | `services/ai/*`, `api/v1/ai.py` | 15 AI-тестов |
| Маскирование `phone/iin/fio/…` в access-логе uvicorn | `core/logging.py` | `test_access_log_redacts_patient_identifiers_in_query` |
| `RoleGate` на клиенте: без гидратированной сессии нужной роли экраны группы не рендерятся (UX; авторизация — на BFF) | `mobile/src/components/domain/RoleGate.tsx` | Waydroid `errors/04` |
| SQLite: версионированная миграция с автобэкапом, файлы 0600; тесты больше не пишут в реальную БД | `services/sqlite_store.py`, `tests/conftest.py` | `test_v1_database_is_migrated_with_backup` |

AI-провайдер по умолчанию — локальный Ollama: клинические заметки не покидают сервер BFF. При облачном провайдере (`AI_PROVIDER=gemini|openai`) заметки передаются внешнему сервису — допустимо только для синтетических данных до заключения DPA.
