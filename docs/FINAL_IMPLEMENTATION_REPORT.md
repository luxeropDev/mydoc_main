> **Историческая редакция.** Актуальные статусы и расхождения между отчётами — `KNOWN_LIMITATIONS.md` (раздел «Дополнения аудита») и `QA_REPORT.md`.

# MyDoc - Connected Care: Финальный отчёт реализации и аудита безопасности (FINAL_IMPLEMENTATION_REPORT.md)

Дата обновления: 2026-12-13  
Проект: **MyDoc - Connected Care** (MedTech Hackathon 2026)

---

## 1. Сводная таблица статусов задач

| Проблема / Задача | Статус | Изменённые файлы | Тест / проверка | Результат |
|---|---|---|---|---|
| **P0.1** Изоляция данных пациента при пустом `DEMO_PATIENT_ID` | **DONE** | `backend/app/core/security.py`, `backend/app/api/v1/mydoc.py`, `backend/app/api/v1/protocols.py`, `backend/app/api/v1/smart_visit.py` | `pytest tests/test_security_p0.py` + живой запрос к BFF | При `session.patient_id=None` все персональные маршруты возвращают `403 PATIENT_IDENTITY_REQUIRED`; чужие ID и записи возвращают `403 FORBIDDEN_PATIENT_DATA`. |
| **P0.2** Строгая проверка Demo Auth | **DONE** | `backend/app/services/auth_service.py` | `test_demo_auth_strict_validation` | Неизвестный телефон, неверный пароль и кросс-ролевой вход отклоняются с `401 INVALID_CREDENTIALS`, токен не выдаётся. |
| **P0.3** Устранение 403 «Выбрать из базы» у пациента | **DONE** | `mobile/app/(patient)/booking-confirm.tsx` | `tsc --noEmit` + ревью кода | Вызов `api.getPatients` удалён из пациентского экрана; используются данные сессии (`session.patient_id`) или ручной ввод; `/api/v1/patients` остался doctor-only. |
| **P1.1** Перенос записи на мобильной стороне (`PATCH /appointments/{id}`) | **DONE** | `mobile/src/types/api.ts`, `mobile/src/services/api.ts`, `mobile/app/(patient)/appointment-detail.tsx`, `backend/app/schemas/booking.py`, `backend/app/api/v1/mydoc.py` | `test_reschedule_appointment_checks_slot_conflict_and_succeeds`, `tsc --noEmit`, iOS Metro bundle | Полный сценарий выбора даты/слота, проверка конфликта 409 на BFF, инвалидация кэша и перепланирование локального напоминания. На реальном API проверен локально (без создания лишних тестовых записей). |
| **P1.2** Поиск пациента врачом по ФИО, ИИН и телефону | **DONE** | `mobile/app/(doctor)/(tabs)/patients.tsx`, `mobile/src/services/api.ts` | `tsc --noEmit` + проверка `GET /patients` в MyDoc API | Автоопределение типа (ФИО / 12-значный ИИН / телефон), валидация, debounce 350ms, кнопка очистки, отмена устаревших запросов через `AbortSignal`. |
| **P1.3** Протокол: визуальный бланк, демо-печать/подпись и экспорт PDF | **DONE** | `mobile/app/(doctor)/protocol-preview.tsx`, `mobile/package.json`, `mobile/app.json` | `tsc --noEmit`, `npx expo install --check`, iOS Metro bundle | Медицинский бланк, векторный SVG-макет подписи и печати с пометкой `ДЕМО-МАКЕТ` (без ЭЦП), экспорт PDF через `expo-print` и системный Share через `expo-sharing`. |
| **P1.4** Реальные локальные уведомления | **DONE** | `mobile/src/services/notifications.ts`, `mobile/app/(patient)/(tabs)/profile.tsx`, `mobile/app/(patient)/booking-confirm.tsx`, `mobile/app/(patient)/appointment-detail.tsx` | `tsc --noEmit`, `npx expo install --check`, iOS Metro bundle | Реальное планирование через `expo-notifications` за 1-2 часа до приёма, отмена при отмене записи, перепланирование при переносе, дедупликация, отказ от прошедших записей. |
| **P1.5** Безопасное сохранение сессии (`expo-secure-store`) | **DONE** | `mobile/src/store/useSessionStore.ts`, `mobile/app/index.tsx`, `mobile/src/services/api.ts` | `tsc --noEmit`, iOS Metro bundle | Токен хранится в `SecureStore`, валидируется при запуске через `/api/v1/auth/me` до показа защищённых экранов, очищается при выходе или 401. |
| **P1.6** Таймауты и `AbortController` в мобильном API-клиенте | **DONE** | `mobile/src/services/api.ts` | `tsc --noEmit`, iOS Metro bundle | Раздельные таймауты (12s BFF / 28s MyDoc proxy), поддержка `AbortSignal`, классификация `REQUEST_ABORTED` / `TIMEOUT_ERROR` / `NETWORK_ERROR`. |
| **P1.7** Оптимизация `get_doctor_schedule` и `MyDocClient` (при сохранении 2s rate limit) | **DONE** | `backend/app/integrations/mydoc_client.py`, `backend/app/api/v1/mydoc.py` | `test_doctor_schedule_optimization_skips_unused_calls_and_reuses_cache` + замер на реальном MyDoc API | Исправлен баг параметра `GET /users` (`branche_id` вместо `branch_id`), добавлен single-flight и 600s TTL кэш справочников. На живом API: `WARM` сократился с **4.01s** до **2.03s** (-49.4%, 1 запрос вместо 4), `doctor_name` теперь заполняется корректно. |
| **P1.8** Перенос локального хранилища JSON на SQLite | **DONE** | `backend/app/services/sqlite_store.py`, `backend/app/services/protocol_service.py`, `backend/app/services/smart_visit_service.py` | `tests/test_sqlite_and_perf.py` (20 конкурентных потоков, миграция, перезапуск) | SQLite WAL-режим, транзакции, индексы, `CHECK (synced_to_mydoc = 0)`, идемпотентная миграция из JSON с сохранением исходных JSON-файлов. |
| **P1.9** Smart Visit: честное позиционирование Privacy-by-Design | **DONE** | `backend/app/schemas/smart_visit.py`, `backend/app/services/smart_visit_service.py`, `mobile/app/(doctor)/smart-visit-brief.tsx`, `mobile/app/(patient)/smart-visit-result.tsx`, `README.md` | Ревью кода и текстов UI | Позиционируется как «Детерминированный клинический структуризатор жалоб (Privacy-by-Design)», без внешней LLM, с разделением исходного текста и черновика. |
| **P1.10** Аудит секретов и Git-истории | **PARTIAL** | `MEDTECH_HACKATHON_MYDOC_FULL.md` (токен удалён из текущего файла) | `git log -S`, `git grep` | Текущие файлы очищены, `backend/.env` в `.gitignore`. **Требует участия пользователя/организаторов:** реальный токен присутствовал в коммите `e0fcaee` (`MEDTECH_HACKATHON_MYDOC_FULL.md`) — рекомендуется ротация токена и очистка истории Git перед публикацией репозитория. |
| **P2** Совместимость Expo SDK 58 и сборка iOS-бандла | **DONE** | `mobile/package.json`, `mobile/app.json` | `npx expo install --check`, `npx expo export --platform ios` | Зависимости актуальны, iOS Hermes bundle собран без ошибок (4145 модулей). |
| **P2** Проверка на Android (Waydroid) в текущей сессии | **NOT TESTED** | — | `waydroid status` (`STOPPED`) | Waydroid остановлен на рабочей машине; в текущей сессии UI-прогон на Android не перезапускался. |
| **P2** Ручной прогон и съёмка скриншотов на физическом iPhone | **NOT TESTED** | `assets/screenshots/ios/.gitkeep` (не изменялась) | Зарезервировано для ручного прогона | По прямому ограничению iOS-скриншоты не создавались; папка `assets/screenshots/ios` оставлена пустой. |

---

## 2. Обнаруженные и исправленные проблемы

1. **Критическая уязвимость изоляции данных (`assert_patient_access`)**: при `DEMO_PATIENT_ID=""` (`session.patient_id is None`) функция возвращала переданный клиентом `patient_id` (или `None`, открывая все записи филиала). Исправлено на строгий отказ `403 PATIENT_IDENTITY_REQUIRED` во всех маршрутах (`journal`, `payments/checks`, `protocols`, `protocols/{id}`, `smart-visit`, `smart-visit/{id}`, `patient-seeing`, `appointments` DELETE/PATCH).
2. **Критическая уязвимость Demo Auth**: неизвестный номер телефона с произвольным паролем >= 3 символов получал валидную сессию. Исправлено на строгую проверку телефона и пароля (через `hmac.compare_digest`) по конфигурации backend с нейтральным сообщением об ошибке и запретом кросс-ролевого входа.
3. **403 в пациентской записи**: кнопка «Выбрать из базы» вызывала doctor-only endpoint `/api/v1/patients`. Удалена из пациентского экрана; пациент использует либо привязанный `session.patient_id`, либо ручной ввод данных.
4. **Дополнительный критический баг реального MyDoc API (`GET /users`)**: обнаружено при живой проверке, что MyDoc REST API v1.1 требует параметр `branche_id` (с буквой `e`), а не `branch_id`. Из-за этого `users` возвращал ошибку, никогда не кэшировался, замедлял `doctor/schedule` на 2 секунды при каждом запросе и оставлял `doctor_name=null`. Исправлено в `_load_branch_maps` и `list_doctor_staff`.
5. **Утечка тестового токена в документации**: реальный `MYDOC_API_TOKEN` найден в файле `MEDTECH_HACKATHON_MYDOC_FULL.md` (коммит `e0fcaee`). Удалён из рабочей копии файла (`<MYDOC_API_TOKEN_REDACTED>`).
6. **Небезопасная перезапись JSON-файлов**: заменена на ACID-транзакции SQLite (WAL-режим, индексы, `CHECK (synced_to_mydoc = 0)`, безопасная идемпотентная миграция из JSON).

---

## 3. Запущенные команды проверки и результаты

1. **Backend pytest**:
   - Команда: `cd backend && PYTHONPATH=. .venv/bin/pytest -v`
   - Результат: **29 passed, 0 failed** (16 исходных + 6 новых P0 security/auth + 7 новых SQLite/concurrency/migration/perf/reschedule).
2. **Mobile TypeScript**:
   - Команда: `cd mobile && npx tsc --noEmit`
   - Результат: **0 errors**.
3. **Expo dependency check**:
   - Команда: `cd mobile && npx expo install --check`
   - Результат: **Dependencies are up to date** (включая `expo-notifications`, `expo-print`, `expo-sharing`).
4. **iOS Metro Bundler (проверка сборки без Xcode)**:
   - Команда: `cd mobile && npx expo export --platform ios --output-dir /tmp/mydoc-ios-check`
   - Результат: **Успешно** (`4145 modules`, Hermes iOS bundle 7.2 MB, 0 ошибок резолвинга маршрутов и модулей).
5. **Живая read-only проверка реального MyDoc API v1.1**:
   - Проверены: `GET /branches` (`MD` id=2, `MD - 2` id=19), `GET /bookingservices` (19 услуг), `GET /doctor/schedule` (50 записей, `doctor_name` заполнен; COLD 7.91s -> WARM **2.03s**), `GET /doctor/staff` (6 сотрудников), `GET /patients` (маскирование телефона и ИИН), изоляция несвязанного пациента (`403 PATIENT_IDENTITY_REQUIRED`).

---

## 4. Что проверено только локально и что ограничено API

- **Проверено только локально (unit/mock tests)**: `PATCH /appointments/{id}` (конфликт 409 и успешный перенос), SQLite конкурентная запись/миграция, отображение PDF/уведомлений/SecureStore (проверены сборкой TypeScript + Metro iOS bundle, требуют финальной ручной проверки на физическом iPhone).
- **Ограничения MyDoc API v1.1**:
  - Нет официального API авторизации -> используется Demo Auth.
  - Нет API сохранения/синхронизации медицинских протоколов и ЭЦП -> локальный SQLite (`synced_to_mydoc=false`) и демонстрационный PDF-макет (`ДЕМО-МАКЕТ`).
  - Нет серверных push-уведомлений -> локальные напоминания на устройстве (`expo-notifications`).
  - `GET /patient-seeing` возвращает 404 на тестовом подписчике -> мягкая обработка без фиктивных данных.

---

## 5. Действия для финальной проверки на физическом iPhone

1. Запустите backend на ноутбуке:
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. Узнайте локальный IP ноутбука в одной Wi-Fi сети с iPhone (`ip -4 addr`) или поднимите HTTPS-туннель к порту `8000` (например, `cloudflared tunnel --url http://localhost:8000`) и укажите этот URL в `mobile/.env`:
   ```env
   EXPO_PUBLIC_API_BASE_URL=http://<LAN_IP_НОУТБУКА>:8000
   ```
3. Запустите Expo в режиме туннеля:
   ```bash
   cd mobile
   npx expo start --tunnel
   ```
4. Отсканируйте QR-код на физическом iPhone в приложении **Expo Go** и пройдите ручные сценарии (вход, перезапуск приложения для проверки SecureStore, запись, перенос, отмена, локальные напоминания, поиск пациента по ФИО/ИИН/телефону, Smart Visit, предпросмотр протокола и экспорт PDF через iOS Share Sheet).
5. **Обязательное действие по безопасности**: попросите организаторов отозвать/перевыпустить тестовый `MYDOC_API_TOKEN`, который ранее попал в коммит `e0fcaee` (`MEDTECH_HACKATHON_MYDOC_FULL.md`), и при публикации репозитория очистите историю Git.
