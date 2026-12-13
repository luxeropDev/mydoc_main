# MyDoc REST API v1.1 — Контракт интеграции (API_CONTRACT.md)

Источник истины: `MEDTECH_HACKATHON_MYDOC_FULL.md` (Часть 4, REST API v1.1).

## Общие правила
- **Base URL**: `https://api.my-doc.kz/api/`
- **Авторизация**: `Authorization: <MYDOC_API_TOKEN>` (без префикса `Bearer`). Хранится только на backend.
- **Часовой пояс**: `Asia/Almaty` (`UTC+5`). В `last_update_time` / `update_after` передавать `YYYY-MM-DD HH:MM:SS` без `Z` и `+05:00`.
- **Rate Limit**: по официальной документации REST API v1.1 — **не более 1 запроса в 2 секунды**. На backend реализован централизованный сериализованный rate limiter (`MYDOC_RATE_LIMIT_INTERVAL_SEC=2.0` по умолчанию).
- **Конверт ответа**:
```json
{
  "IsSuccess": true,
  "Error": null,
  "Data": {},
  "Pagination": null
}
```
> **Критично**: HTTP 200 может содержать `"IsSuccess": false`. Всегда проверять `IsSuccess` и обрабатывать `Error` как бизнес-ошибку.

---

## Используемые Endpoints MyDoc API

| # | Метод и путь | Обязательные параметры | Опциональные параметры | Назначение и ключевые поля ответа | Ограничения / Примечания |
|---|---|---|---|---|---|
| 1 | `GET /branches` | — | `id`, `name`, `short_name`, `director`, `bin`, `page`, `limit` | Список филиалов (`id`, `name`, `short_name`, `director`, `bin`) | Офсетная пагинация. Кэшируется на backend. |
| 2 | `GET /branches/{id}` | `id` (path) | — | Карточка филиала | 404 если нет прав. |
| 3 | `GET /patients` | — | `id`, `branch_id`, `fio`, `phone`, `iin`, `last_update_time`, `cursor`, `limit` | Список пациентов (`id`, `branch_id`, `fio`, `dob`, `sex`, `phone`, `iin`, `resident`, `online_access`) | Курсорная пагинация. Не логировать ПДн. |
| 4 | `POST /patients` | `branch_id`, `source`, `country_id`, `cl_name`, `cl_dob` (`dd.mm.YYYY`), `cl_sex` (`0`/`1`), `cl_phone` (цифры с префиксом), `cl_resident` (`0`/`1`), `cl_iin` (12 цифр если `cl_resident=1`) / `cl_passport` (если `0`) | `rec_address`, `rec_client_flat` | Создание пациента или возврат существующего по ИИН | `source` брать только из `/patientsources`. |
| 5 | `GET /patientsources` | — | `id`, `name`, `page`, `limit` | Источники пациентов (`id`, `name`) | Не привязан к филиалам. Не хардкодить ID. |
| 6 | `GET /countries` | — | `id`, `name`, `code`, `prefix`, `page`, `limit` | Справочник стран (`id`, `flag`, `name`, `prefix`, `code`, `mask`) | Используется для `country_id` и маски телефона. |
| 7 | `GET /services` | — | `id`, `cat_id`, `branch_id`, `name`, `status`, `page`, `limit` | Общий справочник услуг (`id`, `branch_id`, `cat_id`, `name`, `cost`, `duration`, `isonline`, `status`) | Офсетная пагинация. |
| 8 | `GET /servicecategories` | — | `id`, `branch_id`, `name`, `page`, `limit` | Категории услуг (`id`, `branch_id`, `name`) | Офсетная пагинация. |
| 9 | `GET /bookingservices` | `branch_id` | `service_ids`, `staff_id` | Онлайн-услуги и их категории (`Data.categories[]`, `Data.services[]` с `cost`, `minCost`, `maxCost`, `duration` в сек., `slots_count`, `first_date`) | Только услуги с реальными окнами. |
| 10 | `GET /bookingstaff` | `branch_id` | `service_ids` | Врачи для онлайн-записи (`id`, `fullname`, `position`, `photo`, `reviews_count`, `rating`, `duration`, `cost`, `sort`) | Только врачи со свободными окнами. |
| 11 | `GET /bookingavailability` | `branch_id`, `service_ids`, `staff_id` | `datetime` (`YYYY-MM-DD`) | Свободные слоты на день (`date`, `slots[{from, to, from_time, to_time}]`, `available_dates[]`, `min_duration`) | Не генерировать фиктивные слоты. |
| 12 | `POST /appointments` | `branch_id`, `master_id`, `service_ids` (CSV), `day` (`YYYY-MM-DD`), `time_from` (`HH:MM`), `country_id`, `source` + (`cl_id` ИЛИ `cl_*`) | `rec_address`, `rec_client_flat`, `cl_need_update` | Создание записи (`id`, `token`, `day`, `time_from`, `time_to`, `master_id`, `patient_id`, `is_new_patient`, `total_cost`, `duration`) | Существующий `cl_id` должен иметь `online_access=1`. Не ретраить автоматически! |
| 13 | `DELETE /appointments/{id}` | `id` (path) | `branch_id`, `calling_res`, `comment` (query) | Отмена записи (soft delete `rec_status=0`) | Идемпотентный soft delete. |
| 14 | `PATCH /appointments/{id}` | `id` (path), `day`, `time_from`, `master_id`, `service_ids` (body) | — | Перенос записи | Пациент и филиал не меняются. |
| 15 | `GET /journal` | — | `id`, `patient_id`, `branch_id`, `master_id`, `status`, `rec_status`, `day`, `reg_from`, `dateadd`, `last_update_time`, `cursor` | Журнал записей (`day`, `timefrom`, `timeto` — Unix ts; `status`: 1-ожидание, 2-пришёл, 3-не пришёл, 4-подтвердил, 5-предоплата; `details[]`) | В примере документации ключ `reg_from ` может иметь пробел — парсить оба варианта. |
| 16 | `GET /patient-seeing` | — | `id`, `patient_id`, `user_id`, `branch_id`, `status`, `create_date`, `last_update_time`, `cursor`, `limit` | Осмотры (`id`, `patient_id`, `user_id`, `create_date`, `status`, `details[{detail_id, group_num, group_name, data}]`) | **Строго передавать `status=1`** по указанию организатора. Обрабатывать 404/пустой ответ мягко. |
| 17 | `GET /worktime` | — | `id`, `branch_id`, `user_id`, `doc_id`, `is_staff`, `day`, `page`, `limit` | Рабочий график врачей (`day`, `time_from`, `time_to`, `doc_id`, `user_id`, `is_staff`) | Unix timestamps. |
| 18 | `GET /users` | — | `id`, `branche_id` (с буквой `e` в API MyDoc v1.1!), `username`, `fullname`, `page`, `limit` | Сотрудники (`id`, `fullname`, `username`) | Используется для отображения ФИО врачей. |
| 19 | `GET /positions` | — | `id`, `branch_id`, `name`, `page`, `limit` | Должности (`id`, `name`, `description`, `branch_id`) | Офсетная пагинация. |
| 20 | `GET /userpositions` | — | `id`, `user_id`, `pos_id`, `branch_id`, `page`, `limit` | Связь сотрудник ↔ должность (`user_id`, `pos_id`, `branch_id`) | `pos_id` может приходить строкой. |
| 21 | `GET /paymentchecks` | — | `id`, `branch_id`, `patient_id`, `status`, `page`, `limit` | Фискальные чеки (`id`, `number`, `money`, `type`, `time`, `url`, `status`) | Только чтение (информационно). |

---

## Backend BFF API (маршруты нашего FastAPI шлюза)

Мобильное приложение обращается **только** к нашему FastAPI backend (`/api/v1/...`), никогда напрямую к `api.my-doc.kz`. Все защищённые маршруты требуют заголовок `Authorization: Bearer <session_token>` и проверяют срок действия сессии, роль (`patient` / `doctor`), доступ к филиалу (`allowed_branch_ids`) и принадлежность данных пациента:

- `GET /health` — проверка состояния сервиса и конфигурации (публичный).
- `GET /api/v1/auth/demo-hints` — список безопасных подсказок ролей без паролей (публичный).
- `POST /api/v1/auth/demo-login` — демонстрационная авторизация (роль `patient` / `doctor`, телефон, пароль/код) с выдачей подписанного сессионного токена (`demo_mode: true`).
- `GET /api/v1/auth/me` — проверка текущей сессии.
- `POST /api/v1/auth/logout` — отзыв текущего сессионного токена.
- `GET /api/v1/branches`, `GET /api/v1/branches/{branch_id}` — прокси `/branches` с фильтрацией по `allowed_branch_ids`.
- `GET /api/v1/meta/countries`, `GET /api/v1/meta/patient-sources` — прокси справочников (кэшируемые).
- `GET /api/v1/booking/services` — прокси `GET /bookingservices`.
- `GET /api/v1/booking/staff` — прокси `GET /bookingstaff`.
- `GET /api/v1/booking/availability` — прокси `GET /bookingavailability`.
- `POST /api/v1/appointments` — валидация и прокси `POST /appointments`.
- `DELETE /api/v1/appointments/{id}` — прокси `DELETE /appointments/{id}`.
- `PATCH /api/v1/appointments/{id}` — проверка принадлежности записи пациенту, проверка актуальности слота и прокси `PATCH /appointments/{id}`.
- `GET /api/v1/journal` — прокси `GET /journal` + обогащение названиями услуг/врачей (строгая изоляция по `session.patient_id`, 403 при отсутствии `patient_id` у пациента).
- `GET /api/v1/patients`, `POST /api/v1/patients` — прокси `/patients` (**только для роли `doctor`**, поиск по `fio`, `iin`, `phone`; телефоны и ИИН маскируются).
- `GET /api/v1/patient-seeing` — прокси `GET /patient-seeing` с принудительным `status=1` и мягкой обработкой 404.
- `GET /api/v1/doctor/schedule` — агрегация `GET /journal` + `GET /worktime` (**только для роли `doctor`**).
- `GET /api/v1/doctor/staff` — список врачей филиала (**только для роли `doctor`**).
- `GET /api/v1/payments/checks` — прокси `GET /paymentchecks` (только чтение).
- `GET /api/v1/reviews`, `GET /api/v1/reviews/summary` — прокси `GET /reviews` и `GET /compilereviews`.
- `GET / POST / PATCH /api/v1/smart-visit` — локальное хранилище анкет Smart Visit (`PATCH` — только для роли `doctor`).
- `GET / POST / PUT /api/v1/protocols` — локальное хранилище черновиков протоколов с `synced_to_mydoc: false` (`POST`/`PUT` — только для роли `doctor`).
