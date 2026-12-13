# REQUIREMENTS_TRACEABILITY.md

_Обновлено: 2026-12-13. ТЗ: `MEDTECH_HACKATHON_MYDOC_FULL.md`, ч. 3 §4–6 + ответы организатора. Статусы: PASS / PARTIAL / BLOCKED / NOT_IMPLEMENTED / NOT_TESTED. PASS ставится только при фактическом подтверждении (автотест и/или прогон в Waydroid в этой сессии)._

| ID | Требование ТЗ | Реализация | Тип | Тест / доказательство | Статус |
|---|---|---|---|---|---|
| R1 | Единое приложение для всех клиник | Одно Expo-приложение, клиники = филиалы подписчика из `/branches`; новый филиал подключается без релиза | Mobile + API | Waydroid: оба филиала в одном приложении (`artifacts/qa/android/multi-clinic/`) | PASS |
| R2 | Роли пациент / врач | Раздельные группы маршрутов `(patient)`/`(doctor)` + `RoleGate`; роль только из подписанного токена; врачебные endpoint'ы `require_role("doctor")` | Mixed | `test_patient_cannot_use_doctor_ai_endpoint`, `test_security_*`; Waydroid: оба входа | PASS |
| R2a | Вход по телефону WhatsApp и паролю | Demo-auth BFF (API авторизации MyDoc нет — ответ организатора); lockout, единый ответ на ошибки; prod: demo выключен | Local | `test_login_no_account_enumeration_and_lockout`, `test_production_*`; Waydroid: вход по паролю обеих ролей | PARTIAL (официального auth API нет) |
| R2b | Вход врача по одноразовому коду | — (нет метода MyDoc / Green API-доступа) | — | — | NOT_IMPLEMENTED |
| R3 | Идентификация пациента (ИИН) | Пациент привязывается к карте MyDoc (IIN-keyed) по `DEMO_PATIENT_ID` с проверкой телефона карточки; при нескольких карточках с одним телефоном — без привязки (fail-closed). ИИН маскируется | API + Local | `test_patient_binding_on_login[*]` (5 случаев); live: карта #169123 подтверждена | PASS |
| R4 | Кабинет пациента: запись | `/bookingservices → /bookingstaff → /bookingavailability → POST /appointments` (cl_id из сессии, Idempotency-Key) | Real API | **Live write**: запись №305898 создана в Waydroid, сверена в `/journal`; `test_booking_idempotency_*` | PASS |
| R4a | Предстоящие и прошлые посещения | `/journal` пациента, сортировка по дате/времени Алматы | Real API | Waydroid: «Медкарта», главная | PASS |
| R4b | Протоколы пациента | Пациент видит только `completed_local` протоколы (черновики скрыты), раздел «Документы» | Local | `test_protocol_lifecycle_patient_visibility_and_notification` | PASS (backend) / NOT_TESTED в UI пациента |
| R4c | Анализы | Локальный раздел, синтетика `DEMO`, изоляция по филиалу | Local demo | `test_local_records_*`; Waydroid: MD и MD-2 | PASS |
| R4d | Медицинские документы | DEMO-документы + завершённые протоколы; PDF через системный диалог | Local demo | Waydroid: просмотр + PDF | PASS |
| R4e | Фото/видео исследований | Галерея синтетических PNG с авторизованной выдачей; видео не поддерживается | Local demo | `test_records_access_control`; Waydroid: галерея | PARTIAL (без видео) |
| R4f | Бонусы и платежи | Реальные чеки `/paymentchecks` + DEMO-история; бонусы DEMO с изоляцией по филиалу; оплата не имитируется | Mixed | Waydroid: MD 1250 vs MD-2 250 бонусов | PASS |
| R5 | Кабинет врача: расписание и записи | `/journal` + `/worktime` за выбранный день (Asia/Almaty), фильтр по врачу | Real API | `test_doctor_schedule_is_scoped_to_one_almaty_day`; Waydroid: запись №305898 у врача | PASS |
| R5a | Карточка пациента, история обращений | `/patients?id=` + `/journal?patient_id=` | Real API | Waydroid: карточка #169123, 23 обращения | PASS |
| R5b | Результаты исследований | Экран «Анализы, документы, УЗИ» из карточки пациента | Local demo | `test_records_access_control` (врач своего филиала) | PASS (backend) / NOT_TESTED в UI врача |
| R5c | Создание/редактирование протоколов, рекомендации | Редактор: 4 шаблона, черновик/завершение, защита от потери данных, повторное открытие | Local | `test_ai_draft_edit_save_and_reopen_after_restart`, `test_protocol_lifecycle_*`; Waydroid | PASS |
| R6 | Шаблоны документов (специалист, УЗИ, консультация, справка) | Каталог `/api/v1/protocols/templates`, поля/подписи по шаблону | Local | `test_protocol_lifecycle_*` (4 шаблона) | PASS |
| R7 | Документы и подпись (ЭЦП + печать PNG из MyDoc) | Скачивание PDF есть; ЭЦП/печать MyDoc недоступны через API — не имитируются | Local | — | PARTIAL |
| R8 | Мультиклиничность, права, изоляция | `allowed_branch_ids` из токена, fail-closed проверки, проверка владения записью через `/journal?id=` для PATCH/DELETE; данные/платежи/бонусы по филиалам | API + Backend | `test_doctor_cannot_cancel_or_reschedule_appointment_of_foreign_branch`, `test_records_access_control`, `test_cross_branch_*` | PASS (на уровне филиалов подписчика; привязки врач↔филиал в API нет) |
| R9 | Фото/видео из серверного и облачного хранилищ | Нет API хранилищ — локальная галерея | Local demo | см. R4e | PARTIAL |
| R10 | Платежи через WebKassa/Kaspi, без своей платёжной системы | Только чтение чеков, оплата не имитируется | Real API (read) | `/paymentchecks` live; Waydroid | PARTIAL (инициации оплаты нет в API) |
| R11 | WhatsApp (Green API) + push | Уведомления в приложении (события записи/протоколов) + локальные напоминания; Green API не подключён (нет учётных данных), серверный push в Expo Go Android недоступен | Local | `test_notifications_*`, `test_booking_idempotency_*`; Waydroid: экран уведомлений | PARTIAL |
| R12 | Дополнительная функция | **MyDoc AI — Protocol Assistant** (структурирование заметок врача, только черновик, защита от вымысла) + Smart Visit | AI | 15 AI-тестов в `test_final_features.py`; live: Ollama `qwen3.5:4b` (API) | PASS (см. QA_REPORT: UI-прогон и модель) |
| D1 | Два тестовых медцентра | `MD` (2) и `MD - 2` (19) | Real API | Waydroid | PASS |
| D2 | Вход пациента и врача | см. R2 | — | Waydroid | PASS |
| D3 | Запись пациента | см. R4 | — | live write №305898 | PASS |
| D4 | Расписание и карточка | см. R5 | — | Waydroid | PASS |
| D5 | Заполнение и сохранение протокола | см. R5c | — | Waydroid | см. QA_REPORT |
| D6 | Отражение изменений в МИС через API | Запись из приложения появилась в `/journal` и в расписании врача | Real API | №305898 | PASS |
| D7 | Демонстрация на iOS и Android | Android: Waydroid (Expo Go). iOS: `expo export --platform ios` + инструкция Expo Go | Mobile | QA_REPORT, IOS_TESTING_GUIDE | Android PASS / iOS NOT_TESTED на устройстве |
