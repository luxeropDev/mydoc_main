# THREAT_MODEL.md

_Дата: 2026-12-13. Поток: Mobile → BFF (FastAPI) → MyDoc REST API → BFF → Mobile._

| # | Угроза | Вектор | Мера | Доказательство | Остаточный риск |
|---|---|---|---|---|---|
| T1 | Demo-обход в production | `quick_demo`, известные пароли | `demo_auth_effective=False` в production, отказ запуска при `DEMO_AUTH_ENABLED=true`, неизвестный env = production | `test_production_*`, `test_unknown_env_*` | VERIFIED (unit); сам production без auth-провайдера не функционален |
| T2 | Подмена роли/ID | правка токена, поля тела | HMAC-подпись, роль только из токена, `cl_id` принудительно из сессии | `test_role_cannot_be_chosen…`, `test_bound_patient_booking_forces_own_cl_id` | низкий |
| T3 | BOLA/IDOR пациента | чужой `patient_id` | `assert_patient_access`, фильтрация ответов | `test_patient_cannot_call_doctor_endpoints_or_use_foreign_ids`, `test_security_p0.py` | низкий |
| T4 | Доступ к чужому филиалу | `branch_id` / пропуск `branch_id` | `assert_branch_access`, `require_branch` на мутациях, фильтр списков | `test_cross_branch_access_denied_two_branches`, `test_services_without_branch_*`, `test_cancel_and_reschedule_require_branch` | средний (модель филиалов врача — см. SECURITY.md) |
| T5 | Перебор аккаунтов / паролей | demo-login | единый ответ, lockout 429 | `test_login_no_account_enumeration_and_lockout` | средний при multi-worker |
| T6 | Повтор отозванного токена | replay после logout | хеш в SQLite, переживает рестарт | `test_revoked_token_rejected_and_survives_restart` | низкий (нет refresh/ротации) |
| T7 | Утечка MyDoc token | mobile bundle/логи/ошибки | токен только в backend `.env`; клиент не логирует Authorization; ошибки без токена | `test_no_retry_for_mutating_requests_and_secrets_not_in_errors` | низкий |
| T8 | Двойное создание записи | retry POST | POST/PATCH/DELETE не ретраятся | `test_upstream_errors_do_not_leak_and_post_not_retried` | низкий |
| T9 | Утечка ПДн через БД/архив | `mydoc_local.db` в Git | убрана из индекса, 0600/0700, `.gitignore` | `test_local_db_not_tracked_by_git` | **История Git содержит прошлые версии БД** (по условию задачи история не менялась) — высокий для публичного репозитория |
| T10 | Раскрытие внутренностей | stack trace, `/docs` | общий обработчик 500, docs выкл. в production | `test_headers_request_id_and_no_stacktrace`, `test_production_login_and_quick_demo_blocked` | низкий |
| T11 | Сетевой периметр | bind 0.0.0.0 | дефолт 127.0.0.1 | `test_default_bind_is_loopback` | `.env` пользователя может переопределять |
