# THREAT_MODEL.md

_Дата: 2026-12-13. Поток: Mobile → BFF (FastAPI) → MyDoc REST API → BFF → Mobile._

| # | Угроза | Вектор | Мера | Доказательство | Остаточный риск |
|---|---|---|---|---|---|
| T1 | Demo-обход в production | `quick_demo`, известные пароли | `demo_auth_effective=False` в production, отказ запуска при `DEMO_AUTH_ENABLED=true`, неизвестный env = production | `test_production_*`, `test_unknown_env_*` | VERIFIED (unit); сам production без auth-провайдера не функционален |
| T2 | Подмена роли/ID | правка токена, поля тела | HMAC-подпись, роль только из токена, `cl_id` принудительно из сессии | `test_role_cannot_be_chosen…`, `test_bound_patient_booking_forces_own_cl_id` | низкий |
| T3 | BOLA/IDOR пациента | чужой `patient_id` | `assert_patient_access`, фильтрация ответов | `test_patient_cannot_call_doctor_endpoints_or_use_foreign_ids`, `test_security_p0.py` | низкий |
| T4 | Доступ к чужому филиалу | `branch_id` / пропуск / подмена `branch_id` | `assert_branch_access`, `require_branch`, проверка владения записью через `/journal?id=` перед PATCH/DELETE | `test_cross_branch_access_denied_two_branches`, `test_doctor_cannot_cancel_or_reschedule_appointment_of_foreign_branch` | низкий–средний (модель филиалов врача — см. SECURITY.md) |
| T5 | Перебор аккаунтов / паролей | demo-login | единый ответ, lockout 429 | `test_login_no_account_enumeration_and_lockout` | средний при multi-worker |
| T6 | Повтор отозванного токена | replay после logout | хеш в SQLite, переживает рестарт | `test_revoked_token_rejected_and_survives_restart` | низкий (нет refresh/ротации) |
| T7 | Утечка MyDoc token | mobile bundle/логи/ошибки | токен только в backend `.env`; клиент не логирует Authorization; ошибки без токена | `test_no_retry_for_mutating_requests_and_secrets_not_in_errors` | низкий |
| T8 | Двойное создание записи | retry/двойной тап POST | POST не ретраится; `Idempotency-Key` | `test_upstream_errors_do_not_leak_and_post_not_retried`, `test_booking_idempotency_prevents_duplicate_post` | низкий (in-process) |
| T9 | Утечка ПДн через БД/архив | `mydoc_local.db` в Git | убрана из индекса, 0600/0700, `.gitignore` | `test_local_db_not_tracked_by_git` | **История Git содержит прошлые версии БД** (по условию задачи история не менялась) — высокий для публичного репозитория |
| T10 | Раскрытие внутренностей | stack trace, `/docs` | общий обработчик 500, docs выкл. в production | `test_headers_request_id_and_no_stacktrace`, `test_production_login_and_quick_demo_blocked` | низкий |
| T11 | Сетевой периметр | bind 0.0.0.0 | дефолт 127.0.0.1 | `test_default_bind_is_loopback` | `.env` пользователя может переопределять |
| T12 | AI придумывает диагноз/назначение | галлюцинации LLM | промпт-запрет, строгая схема, проверка «заземления» по тексту врача, числа только из исходника, дедупликация, фильтр фраз-намерений, всегда `draft`, ручное применение по полям | `test_ai_invented_*`, `test_ai_same_sentence_*`, `test_ai_doctor_todo_phrases_*` | средний (эвристика; врач обязан проверить) |
| T13 | Утечка ПДн в LLM | ИИН/телефон в заметках, облачный провайдер | запрет ИИН/телефонов во входе (422), карточка пациента в AI не передаётся, по умолчанию локальный Ollama | `test_ai_input_too_long_and_pii_rejected_before_provider_call` | низкий (ФИО в свободном тексте не детектируется) |
| T14 | Злоупотребление AI | пациент/перебор | `require_role("doctor")`, rate limit на врача, лимит входа/выхода | `test_patient_cannot_use_doctor_ai_endpoint`, `test_ai_rate_limited_per_doctor` | низкий |
| T15 | ПДн в логах | `?phone=`/`?iin=` в access-логе | фильтр маскирования | `test_access_log_redacts_patient_identifiers_in_query` | низкий |
| T16 | Выдуманные медданные у реальных карт | DEMO-сид для любой карты | сид только для `DEMO_PATIENT_ID` | `test_synthetic_records_only_for_official_test_patient` | низкий |
