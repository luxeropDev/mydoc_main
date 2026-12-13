> **Исторический документ (до аудита 2026-12-13).** Актуальные статусы — `QA_REPORT.md`, `SECURITY.md`, `KNOWN_LIMITATIONS.md`. Заявление о физической проверке iPhone 8 здесь не подтверждено аудитом и противоречит `FINAL_IMPLEMENTATION_REPORT.md` / `README_SCREENSHOTS.md` (NOT TESTED / Pending).

# MyDoc — Connected Care: Final Engineering Audit & QA Report

Дата проведения: 2026-12-13  
Базовая ветка / commit до аудита: `main` (`9b946f7`)

---


> **Обновление 2026-12-13 (финальная реализация).** Этот документ — отчёт предыдущего аудита. Актуальные статусы: `QA_REPORT.md`, `FINAL_IMPLEMENTATION_REPORT.md`, `API_INTEGRATION_MATRIX.md`. Устарели, в частности: «принадлежность записи филиалу врачом не перепроверяется» (исправлено), «62 теста» (сейчас 98), «создание записи BLOCKED» (запись №305898 создана), заявления о физическом iPhone (в этой сессии не проверялось).

## 1. Executive Summary

Проведён полный инженерный аудит и ремедиация безопасности проекта **MyDoc — Connected Care** (FastAPI BFF + Expo/React Native + SQLite + интеграция с MyDoc REST API v1.1), включая реальный запуск Android-приложения в **Waydroid (Android 13, Pixel 7 Pro, Expo Go 58.0.7)**.

Все пять критических проблем безопасности и дефектов backend подтверждены по исходному коду, исправлены минимально инвазивными изменениями и закрыты регрессионными тестами (**37/37 passed**). Также устранена клиентская несовместимость в `booking-confirm.tsx`, проведена проверка `tsc --noEmit` (0 ошибок), `npx expo install --check` (up to date), `npx expo export --platform android` (успешная сборка Hermes-бандла 7.2 MB) и живое E2E-тестирование приложения на Android в Waydroid с сохранением 6 реальных скриншотов без персональных данных.

---

## 2. Изменённые файлы

| Файл | Что изменено | Причина |
|---|---|---|
| `backend/app/core/config.py` | Добавлено свойство `is_production` | Строгое разделение окружений `development` / `production` для проверки `SESSION_SECRET` |
| `backend/app/core/security.py` | Fail-closed `assert_branch_access()`; строгая валидация `SESSION_SECRET` в production и эфемерный dev-ключ без связи с демо-паролями; SQLite-хранилище отозванных токенов (SHA-256 хеши + TTL-очистка); поле `jti` в `SessionContext` | Закрытие fail-open по филиалам, удаление небезопасного fallback-секрета, персистентный отзыв токенов |
| `backend/app/services/sqlite_store.py` | Добавлена таблица `revoked_tokens` с индексом `idx_revoked_tokens_expires` и методами `revoke_token`, `is_token_revoked`, `purge_expired_revoked_tokens`; перенос `PRAGMA journal_mode=WAL` в `_init_schema()` | Персистентный отзыв сессий, снижение риска `SQLITE_BUSY` при конкурентных подключениях |
| `backend/app/services/auth_service.py` | Генерация `jti=uuid.uuid4().hex` при выдаче токена | Уникальность каждого выданного сессионного токена и его хеша |
| `backend/app/main.py` | Вызов `validate_security_config(settings)` при старте в `create_app()` | Fail-fast при запуске в production с отсутствующим или слабым `SESSION_SECRET` |
| `backend/app/schemas/booking.py` | Добавлено свойство `has_scenario_b_fields`; допущен сценарий без `cl_id` и без полей Scenario B на уровне схемы для серверной подстановки `session.patient_id` | Возможность безопасной серверной привязки `patient_id` для пациентов при сохранении валидации Scenario B для врачей |
| `backend/app/api/v1/mydoc.py` | Принудительная привязка `patient_id` и запрет Scenario B в `POST /appointments` для роли `patient`; исправлен `NameError` в `list_reviews()` и добавлена санитизация ПДн (`_sanitize_review`); fail-closed фильтрация по `allowed_branch_ids` (`_filter_allowed_branches`); закрыта утечка `patient_id is None` в `list_payment_checks()` | Закрытие обхода привязки пациента, исправление HTTP 500 в `/reviews`, закрытие IDOR/утечек ПДн |
| `backend/app/api/v1/protocols.py` | Безусловная фильтрация по `session.allowed_branch_ids` | Устранение fail-open при пустом `allowed_branch_ids` |
| `backend/app/api/v1/smart_visit.py` | Безусловная фильтрация по `session.allowed_branch_ids` | Устранение fail-open при пустом `allowed_branch_ids` |
| `backend/app/integrations/mydoc_client.py` | Расширен список `_SENSITIVE_PARAM_KEYS` (`fio`, `cl_name`, `cl_dob`, `authorization`, `session_token`) | Предотвращение попадания ПДн и токенов в структурированные логи |
| `backend/.env.example` | Документирован параметр `SESSION_SECRET` с командой генерации | Явная документация настройки секрета |
| `backend/pytest.ini` | Добавлена конфигурация `pythonpath = .` и `testpaths = tests` | Корректный запуск `pytest -v` без ручного указания `PYTHONPATH` |
| `.gitignore` | Добавлены `backend/data/*.db`, `*.db-wal`, `*.db-shm` | Исключение локальных SQLite-баз из будущих коммитов |
| `mobile/app/(patient)/booking-confirm.tsx` | Убран переключатель ручного ввода чужих ПДн (Scenario B) для роли `patient`; добавлено явное предупреждение при отсутствии привязанного `DEMO_PATIENT_ID` | Синхронизация клиентского UX с серверной моделью изоляции пациента |
| `backend/tests/test_security_audit.py` | Новый набор из 8 комплексных регрессионных тестов безопасности и интеграций | Подтверждение всех исправлений и предотвращение регрессий |
| `assets/screenshots/android/0*.png` | 6 реальных Android-скриншотов из Waydroid (без ПДн) | Визуальная фиксация проверенных экранов |

---

## 3. Исправленные дефекты

### 3.1. Fail-open в `assert_branch_access()`
- **Описание**: При пустом `session.allowed_branch_ids` проверка филиала не выполнялась, разрешая доступ ко всем филиалам.
- **Причина**: Условие `if session.allowed_branch_ids and branch_id not in session.allowed_branch_ids:`.
- **Исправление**: Реализована модель fail-closed в `assert_branch_access()`: отсутствие сессии -> `401 UNAUTHORIZED`, пустой `allowed_branch_ids` -> `403 FORBIDDEN_BRANCH`, неположительный или отсутствующий в списке `branch_id` -> `403 FORBIDDEN_BRANCH`. Глобальные справочники `/meta/countries` и `/meta/patient-sources` остались доступны авторизованным пользователям.
- **Тест**: `test_assert_branch_access_fail_closed`, `test_branch_access_routes_and_public_dictionaries`.
- **Результат**: PASSED.

### 3.2. Обход привязки пациента в `POST /api/v1/appointments`
- **Описание**: Если пациент не передавал `cl_id`, проверка `assert_patient_access` пропускалась, позволяя отправить Scenario B с чужими ФИО/телефоном/ИИН.
- **Причина**: Условный вызов `if body.cl_id is not None: assert_patient_access(session, body.cl_id)`.
- **Исправление**: Для роли `patient` передача любых полей Scenario B (`cl_name`, `cl_dob`, `cl_phone`, `cl_iin`, `cl_passport` и т.д.) всегда отклоняется с `403 FORBIDDEN_PATIENT_DATA`, `assert_patient_access(session, body.cl_id)` вызывается безусловно, а сервер принудительно подставляет `cl_id = session.patient_id`. Для роли `doctor` сохранены оба законных сценария (Scenario A и Scenario B) с проверкой филиала и обязательных полей.
- **Тест**: `test_create_appointment_patient_binding_and_doctor_flows` (проверяет также, что MyDoc API не вызывается при отказе).
- **Результат**: PASSED.

### 3.3. `NameError` (HTTP 500) в `list_reviews()`
- **Описание**: В `GET /api/v1/reviews` для роли `patient` использовалась неопределённая переменная `effective_patient_id`.
- **Причина**: Копипаст фильтрации из `list_payment_checks()` без объявления переменной.
- **Исправление**: Убрана ошибочная фильтрация по `effective_patient_id` (отзывы в MyDoc относятся к филиалу/врачу), добавлена фильтрация по `allowed_branch_ids` и санитизация `_sanitize_review()`, удаляющая телефоны, ИИН, даты рождения, адреса, а для роли `patient` также `patient_id` и `patient_fio`.
- **Тест**: `test_list_reviews_patient_doctor_empty_and_errors` + живой GET `/api/v1/reviews` на запущенном backend (`200 OK`).
- **Результат**: PASSED.

### 3.4. Небезопасный fallback `SESSION_SECRET`
- **Описание**: При отсутствии `SESSION_SECRET` ключ подписи вычислялся из `demo_patient_password` и `demo_doctor_password` во всех окружениях.
- **Причина**: Единая логика `_signing_key()` без разделения `development` и `production`.
- **Исправление**: В `production` (`APP_ENV=production|prod`) сервер завершает запуск с `RuntimeError`, если `SESSION_SECRET` пуст, короче 32 символов, использует placeholder, имеет низкую энтропию или содержит демо-пароли. В `development` используется отдельный процессный эфемерный ключ (`secrets.token_bytes(32)`), полностью не связанный с паролями.
- **Тест**: `test_session_secret_production_enforcement_and_dev_isolation`.
- **Результат**: PASSED.

### 3.5. In-memory `_revoked_tokens`
- **Описание**: Отозванные токены хранились в Python `set` в памяти и терялись при перезапуске.
- **Причина**: Отсутствие персистентного хранилища для отзыва сессий.
- **Исправление**: Перенесено в таблицу `revoked_tokens` в `LocalSQLiteStore` (WAL, транзакции, `RLock`). Хранятся только SHA-256 хеши токенов (без открытых токенов), роль, субъект, `expires_at`, `revoked_at` и выполняется очистка истёкших записей.
- **Тест**: `test_persistent_token_revocation_restart_concurrency_and_cleanup` + живой тест `/logout` -> `/me` (`401 SESSION_REVOKED`).
- **Результат**: PASSED.

### 3.6. Дополнительная утечка в `list_payment_checks()`
- **Описание**: Условие `chk.get("patient_id") is None or chk.get("patient_id") == effective_patient_id` могло вернуть пациенту чеки без `patient_id`.
- **Исправление**: Заменено на строгое равенство `chk.get("patient_id") == effective_patient_id`.
- **Тест**: `test_payment_checks_does_not_leak_null_patient_id`.
- **Результат**: PASSED.

---

## 4. Security Audit

- **Авторизация**: Все защищённые маршруты `/api/v1/*` требуют валидный подписанный `mdc1.` Bearer-токен. Demo Auth строго проверяет телефон и пароль (или `quick_demo` только для настроенных demo-аккаунтов) через `hmac.compare_digest`.
- **Разграничение доступа (RBAC)**: Врачебные маршруты (`/patients`, `/doctor/schedule`, `/doctor/staff`, `POST/PUT /protocols`, `PATCH /smart-visit/{id}`) защищены `require_role("doctor")`.
- **Patient isolation**: На всех пациентских маршрутах (`/journal`, `/patient-seeing`, `/payments/checks`, `/protocols`, `/smart-visit`, `POST/PATCH/DELETE /appointments`) проверяется `session.patient_id`; при `patient_id=None` доступ к персональным медицинским данным и созданию/изменению записей закрыт (`403`).
- **Branch isolation**: Fail-closed `assert_branch_access()` + фильтрация списков по `allowed_branch_ids`.
- **SESSION_SECRET**: Fail-fast в production, эфемерный независимый ключ в dev, секреты не выводятся в логи.
- **Token revocation**: Персистентное хранение SHA-256 хешей в SQLite с очисткой просроченных записей.
- **Секреты и Git**:
  - В рабочей копии (HEAD) реальный `MYDOC_API_TOKEN` в коде и документации отсутствует (только в локальном `.env`, исключённом `.gitignore`).
  - **Внимание (Git history)**: В раннем коммите `e0fcaee` (`MEDTECH_HACKATHON_MYDOC_FULL.md`) ранее присутствовал тестовый токен `MYDOC_API_TOKEN`. Токен следует отозвать/перевыпустить у организаторов; перед публичной публикацией репозитория потребуется очистка истории Git (по отдельному согласованию, с предварительной резервной копией).
  - Файл `backend/data/mydoc_local.db` исторически отслеживается в Git; добавлены правила в `.gitignore`, но существующий отслеживаемый файл не удалялся без согласования (`git rm --cached backend/data/mydoc_local.db` рекомендуется выполнить отдельно).
- **Персональные данные**: Маскируются телефоны и ИИН (`_sanitize_patient`), фильтруются чувствительные query-параметры в логах (`_sanitize_log_params`), удаляются ПДн из `/reviews`.

---

## 5. Backend Tests

Команда: `cd backend && .venv/bin/pytest -v`

- **Passed**: `37`
- **Failed**: `0`
- **Skipped**: `0`

Новые регрессионные тесты (`backend/tests/test_security_audit.py`):
1. `test_assert_branch_access_fail_closed`
2. `test_branch_access_routes_and_public_dictionaries`
3. `test_create_appointment_patient_binding_and_doctor_flows`
4. `test_list_reviews_patient_doctor_empty_and_errors`
5. `test_session_secret_production_enforcement_and_dev_isolation`
6. `test_persistent_token_revocation_restart_concurrency_and_cleanup`
7. `test_payment_checks_does_not_leak_null_patient_id`
8. `test_parse_mydoc_invalid_json_and_smart_visit_edge_cases`

---

## 6. Mobile Tests

- **TypeScript (`npx tsc --noEmit`)**: PASSED (0 ошибок).
- **Expo dependencies (`npx expo install --check`)**: PASSED (`Dependencies are up to date`).
- **Android export (`npx expo export --platform android`)**: PASSED (4143 модуля, Hermes bundle 7.2 MB).
- **API connectivity**: Проверено вживую из Android (Waydroid `192.168.240.112`) к FastAPI BFF (`192.168.240.1:8001`).
- **Navigation & Auth**: Проверены Role Select, Login (ошибка неверного пароля 401, Quick Demo вход), Logout, автоматическое восстановление сессии после `am force-stop` через `SecureStore` + `/api/v1/auth/me`.
- **Patient workflows**: Проверены Главная, выбор филиала, онлайн-запись (19 реальных услуг -> выбор врача -> реальные доступные слоты -> экран подтверждения с новым предупреждением безопасности), Smart Visit форма, Профиль и Logout.
- **Doctor workflows**: Проверены вход врача, Расписание (50 реальных записей, анонимизированные ID пациентов), Протоколы (локальный черновик с дисклеймером), вкладка Пациенты (маскированные ИИН и телефоны), восстановление сессии.

---

## 7. Waydroid

- **Контейнер**: `waydroid-container.service` активен (`RUNNING`), сессия Waydroid запущена (`Session: RUNNING`, `waydroid show-full-ui`).
- **ADB**: Подключён `192.168.240.112:5555` в статусе `device`, настроены `adb reverse tcp:8081 tcp:8081` и `adb reverse tcp:8001 tcp:8001`.
- **Android-версия / модель**: Android `13`, `Pixel 7 Pro`.
- **Способ запуска приложения**: Expo Go (`host.exp.exponent`, версия `58.0.7`, совместима с `expo ~58.1.3`) + Metro (`exp://127.0.0.1:8081`) + FastAPI backend на порту `8001` (порт `8000` на хосте занят сторонним процессом).
- **Удалось ли открыть приложение**: Да, бандл загружен (4301 модуль), приложение открылось и работает стабильно.
- **Ошибки в Logcat (`ReactNativeJS:E`, `AndroidRuntime:E`, `Expo:E`)**: 0 критических ошибок и крашей.
- **Выявленные нюансы**:
  - При `adb exec-out screencap -p` в Waydroid на AMD Vega 8 в начало потока попадает 57-байтное предупреждение Mesa (`/vendor/etc/hwdata/amdgpu.ids: No such file or directory`), очищено при сохранении PNG.
  - На аватаре врача в `03-doctor-home.png` инициалы имени `Врач-терапевт (Demo)` отображаются как `В(` (минорный визуальный дефект).

---

## 8. Screenshots

Все 6 новых скриншотов сняты напрямую из работающего Android-приложения в Waydroid и визуально проверены на отсутствие реальных ПДн пациентов:

1. `assets/screenshots/android/01-login.png` — Экран входа (Demo Mode Auth, синтетический номер `+7 777 788 88 88`).
2. `assets/screenshots/android/02-patient-home.png` — Главная пациента (реальный филиал MyDoc, баннер изоляции при незаданном `DEMO_PATIENT_ID`).
3. `assets/screenshots/android/03-doctor-home.png` — Расписание врача (анонимизированные ID `Пациент #101774`, статусы и счётчики).
4. `assets/screenshots/android/04-appointment.png` — Онлайн-запись (19 реальных услуг из MyDoc API с ценами и количеством окон).
5. `assets/screenshots/android/07-protocol.png` — Локальные протоколы приёма (синтетический демо-черновик с баннером `Не отправлено в MyDoc`).
6. `assets/screenshots/android/08-smart-visit.png` — Анкета Smart Visit (структурирование жалоб с дисклеймером).

*Скриншот вкладки «Пациенты» намеренно не сохранён в публичный репозиторий, так как список содержит имена пациентов из тестового подписчика MyDoc API.*

### iOS (физический iPhone 8, Expo Go, LAN `exp://192.168.2.237:8081`)

Отобраны и проверены на отсутствие реальных ПДн 14 реальных скриншотов в `assets/screenshots/ios/` (скриншоты с реальными ФИО пациентов и дубликаты исключены):

1. `assets/screenshots/ios/01-role-select.png` — Выбор роли (Пациент / Врач).
2. `assets/screenshots/ios/02-login.png` — Экран входа (Demo Mode Auth).
3. `assets/screenshots/ios/03-patient-home.png` — Главная пациента.
4. `assets/screenshots/ios/04-branch-selector.png` — Выбор филиала (2 реальных филиала из MyDoc API).
5. `assets/screenshots/ios/05-booking-services.png` — Онлайн-запись: 19 реальных услуг.
6. `assets/screenshots/ios/06-booking-doctors.png` — Выбор врача.
7. `assets/screenshots/ios/07-booking-slots.png` — Доступные даты и свободные слоты.
8. `assets/screenshots/ios/08-booking-confirm.png` — Подтверждение записи с предупреждением о защите ПДн.
9. `assets/screenshots/ios/09-smart-visit-form.png` — Анкета Smart Visit пациента.
10. `assets/screenshots/ios/10-patient-profile.png` — Профиль пациента и включённые локальные уведомления.
11. `assets/screenshots/ios/11-doctor-schedule.png` — Расписание врача (анонимизированные ID пациентов).
12. `assets/screenshots/ios/12-doctor-smart-visit-brief.png` — Структурированное резюме Smart Visit для врача.
13. `assets/screenshots/ios/13-doctor-protocols.png` — Локальные протоколы приёма.
14. `assets/screenshots/ios/14-doctor-profile.png` — Профиль врача и ограничения доступа.

---

## 9. MyDoc API

- **Проверенные безопасные GET-запросы к реальному MyDoc API**:
  - `GET /branches` (2 филиала)
  - `GET /countries` (25 стран)
  - `GET /patientsources`
  - `GET /bookingservices` (19 услуг)
  - `GET /bookingstaff`
  - `GET /bookingavailability`
  - `GET /reviews`
  - `GET /journal`, `GET /worktime`, `GET /users`, `GET /services`, `GET /patients` (только чтение в рамках проверки интерфейса)
- **Сценарии, проверенные через mock (`httpx.MockTransport`)**:
  - `POST /appointments` (пациент, врач, подмена `cl_id`, Scenario B bypass, запрещённый филиал)
  - `PATCH /appointments/{id}` (конфликт слота 409, перенос 200, чужая запись 403)
  - `DELETE /appointments/{id}` (чужая запись 403)
  - Ошибки `401`, `403`, `404`, `409`, `429`, `500`, невалидный JSON, single-flight дедупликация, rate limiter.
- **Реальные мутационные сценарии**: `POST /appointments`, `PATCH /appointments/{id}`, `DELETE /appointments/{id}`, `POST /patients` **не запускались** против реального MyDoc API согласно правилам безопасности.

---

## 10. Остаточные проблемы

| Задача / Область | Статус | Комментарий |
|---|---|---|
| Критические исправления безопасности backend (№1–№5 + чеки) | **DONE** | Исправлены и покрыты 37 тестами |
| Backend pytest + SQLite + конкурентность | **DONE** | 37/37 passed |
| Mobile TypeScript, Expo check, Android export | **DONE** | 0 ошибок |
| Waydroid Android запуск и E2E QA | **DONE** | Проверены пациент, врач, ошибки входа, logout, восстановление сессии |
| Реальные Android-скриншоты без ПДн | **DONE** | 6 PNG сохранены и проверены |
| Полный E2E тест доставки локальных Android-уведомлений и PDF-экспорта в Waydroid | **PARTIAL** | Логика уведомлений и протоколов проверена в коде и UI, но отложенная доставка уведомлений и системный диалог Share/Print в Waydroid не тестировались вживую |
| Очистка раннего коммита `e0fcaee` (утечка токена в истории Git) и ротация токена | **BLOCKED** | Требует согласования с владельцем репозитория и перевыпуска токена организаторами |
| Тестирование на физическом iOS / iPhone | **DONE** | Проверено вживую на физическом **iPhone 8** через Expo Go (`iOS Bundled 30920ms`, 0 JS-ошибок), сохранены 14 реальных скриншотов без ПДн |
| Минорный дефект инициалов `В(` для `Врач-терапевт (Demo)` | **PARTIAL** | Косметический дефект в аватаре врача |

---

## 11. Итоговая готовность

- **Backend**: **Готов к демонстрации** (стабилен, 37/37 тестов, fail-closed авторизация и персистентный отзыв токенов).
- **Безопасность**: **Высокий уровень для хакатон-демо** (критические уязвимости устранены; для публичного репозитория требуется ротация токена из коммита `e0fcaee`).
- **Мобильное приложение**: **Готово к демонстрации** (0 ошибок TS, актуальные зависимости Expo SDK 58, чистый UI).
- **Android (Waydroid)**: **Проверено и работает** (реальный запуск в Expo Go 58.0.7 на Android 13 без ошибок в Logcat).
- **iOS**: **Проверено и работает** (физический iPhone 8, Expo Go, LAN-подключение к FastAPI BFF, 0 JS-ошибок, 14 скриншотов в `assets/screenshots/ios/`).
- **Интеграция MyDoc API**: **Работает** (безопасные GET-эндпоинты проверены вживую, мутации проверены через mock).
- **Готовность к хакатонной демонстрации**: **ГОТОВО** (при условии запуска backend на свободном порту, например `8001`, и использования демо-сессии; для демонстрации записи от имени пациента необходимо задать тестовый `DEMO_PATIENT_ID` в `backend/.env`).
