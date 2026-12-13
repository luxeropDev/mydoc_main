# API_INTEGRATION_MATRIX.md

_Обновлено: 2026-12-13 (финальная реализация). Источник требований: `MEDTECH_HACKATHON_MYDOC_FULL.md`, ч. 4 (MyDoc REST API v1.1) и ответы организатора._

Легенда «Проверка»:
- **Live** — вызвано в этой сессии против `https://api.my-doc.kz/api` тестовым токеном организатора (через BFF или диагностический скрипт BFF-клиента).
- **Live write** — изменяющий запрос выполнен вживую (только с официальным тестовым пациентом).
- **Mock** — только автотесты на `httpx.MockTransport`.

## 1. Методы MyDoc, используемые приложением

| Endpoint MyDoc | Метод | Маршрут BFF | Назначение | Проверка | Результат |
|---|---|---|---|---|---|
| `/branches` | GET | `GET /api/v1/branches` | Список филиалов, фильтр по `allowed_branch_ids` сессии | Live | `MD` (id=2), `MD - 2` (id=19) |
| `/branches/{id}` | GET | `GET /api/v1/branches/{id}` | Карточка филиала | Mock | — |
| `/patientsources` | GET | `GET /api/v1/meta/patient-sources` | Обязательный `source` записи | Live | 5 источников (id 53–57) |
| `/countries` | GET | `GET /api/v1/meta/countries` | `country_id` записи | Live | KZ найден |
| `/services`, `/servicecategories` | GET | `/api/v1/services`, `/api/v1/service-categories` | Каталог/имена услуг | Live (через расписание) | фильтр по разрешённым филиалам |
| `/bookingservices` | GET | `GET /api/v1/booking/services` | Онлайн-услуги филиала | Live | MD: 19 услуг, MD-2: 1 услуга |
| `/bookingstaff` | GET | `GET /api/v1/booking/staff` | Врачи для онлайн-записи | Live | MD: 5 врачей, MD-2: 2 врача |
| `/bookingavailability` | GET | `GET /api/v1/booking/availability` | Свободные окна на день | Live | реальные окна, напр. 15.12 08:00 и 14:00 |
| `/appointments` | POST | `POST /api/v1/appointments` | Создание записи (сценарий A, `cl_id` из сессии) | **Live write** | запись **№305898** (MD, 15.12.2026 14:00, УЗИ почек) создана из приложения в Waydroid и сверена в `/journal?id=305898` |
| `/appointments/{id}` | DELETE | `DELETE /api/v1/appointments/{id}` | Отмена | Mock | проверка принадлежности через `/journal?id=` (fail-closed) |
| `/appointments/{id}` | PATCH | `PATCH /api/v1/appointments/{id}` | Перенос | Mock | то же + проверка слота |
| `/journal` | GET | `/api/v1/journal`, `/api/v1/doctor/schedule` | Записи пациента, расписание врача, проверка владения записью (`id`) | Live | 23 записи тестового пациента; запись №305898 видна врачу |
| `/worktime` | GET | `/api/v1/doctor/schedule` | График смен врачей на день | Live | фильтр `day` (timestamp полуночи Алматы) — см. §3 |
| `/users`, `/positions`, `/userpositions` | GET | `/api/v1/doctor/staff`, имена врачей | Справочник врачей | Live | `branche_id` в `/users` — особенность API |
| `/patients` | GET | `GET /api/v1/patients` (doctor), привязка пациента при входе | Поиск/карточка, сопоставление по телефону | Live | телефон и ИИН маскируются BFF |
| `/patients` | POST | `POST /api/v1/patients` (doctor) | Создание пациента | Mock | не вызывался вживую (не нужен для сценария) |
| `/patient-seeing` | GET | `GET /api/v1/patient-seeing` | Осмотры, **только `status=1`** | Live | на тестовом подписчике: «Ресурс [/api/patient-seeing] не найден» → BFF отдаёт `api_available:false`, ничего не выдумывает |
| `/paymentchecks` | GET | `GET /api/v1/payments/checks` | Реальные чеки (Kaspi/WebKassa) | Live | по тестовому пациенту чеков нет — показан пустой блок «Чеки из MyDoc» |
| `/reviews`, `/compilereviews` | GET | `/api/v1/reviews`, `/api/v1/reviews/summary` | Отзывы/рейтинг | Mock | в тестовой базе отзывов нет |

## 2. Методы, которых нет в MyDoc API v1.1 → локальная реализация

| Функция | Источник | Статус | Что видит пользователь |
|---|---|---|---|
| Авторизация пациента/врача | BFF demo-auth (HMAC-токены) | Local demo | бейдж `Demo`; пациент привязывается к карте MyDoc по телефону |
| Протоколы приёма | SQLite BFF (`local_protocols`) | Local, `sync_status=not_synced` | «Локальный протокол — не отправлен в MyDoc» |
| AI-структурирование протокола | AIProtocolService → Ollama (локально) | AI-assisted draft | «Создано с помощью AI · Черновик · Проверьте и подтвердите» |
| Анализы | SQLite (`local_records`, synthetic) | Local DEMO | бейдж `DEMO` |
| Документы | SQLite DEMO + завершённые локальные протоколы | Mixed (local) | `DEMO` / «Не отправлен в MyDoc», PDF через системный диалог |
| Фото/УЗИ | SQLite + синтетические PNG на BFF (авторизованная выдача) | Local DEMO | `DEMO (синтетическое изображение)`; видео не поддерживается |
| Платежи (история операций) | SQLite DEMO | Demo | «DEMO · не реальная операция»; онлайн-оплата не имитируется |
| Бонусы | SQLite DEMO, изоляция по филиалу | Demo | баланс отдельно для каждого филиала |
| Уведомления в приложении | SQLite `notifications` (события BFF) | Local | «в приложении»; WhatsApp — «не подключено» |
| Локальные напоминания | `expo-notifications` на устройстве | Local | за 1–2 ч до приёма; серверный push в Expo Go Android недоступен (SDK 53+) |
| WhatsApp (Green API) | — | Не подключено (нет учётных данных) | честная пометка; приложение не заявляет отправку |
| Методы MyDoc, не нужные сценарию: `/payments`, `/payments/cancel`, `/journalpayments`, `/journaldatalog`, `/cashboxes`, `/cashboxitems`, `/cashshifts` | — | NOT IMPLEMENTED | — |

## 3. Особенности живого API, выявленные в этой сессии

1. **Время в `/journal` и `/worktime`.** `timefrom/timeto` и `time_from/time_to` приходят как **секунды от полуночи** (`50400` = 14:00), а не как epoch (как в примерах документации). BFF раньше конвертировал их как epoch в UTC+5 и показывал все времена на **5 часов позже**. Исправлено (`app/utils/time_utils.py`), покрыто тестом на реальных значениях записи №305898. `day` — настоящий epoch полуночи Asia/Almaty.
2. **`/worktime` без `day`** возвращает самые старые записи (май 2026) — врач видел устаревший график. BFF теперь всегда передаёт `day` выбранной даты.
3. **`/patients?phone=`** по телефону тестового пациента возвращает 5 карточек (другие команды создавали дубликаты). Поэтому при входе пациент привязывается к `DEMO_PATIENT_ID` только после проверки, что телефон карточки совпадает; при неоднозначности сессия не привязывается (fail-closed).
4. `/patient-seeing` на тестовом подписчике отсутствует (ответ «не найден»).
5. Rate limit: BFF соблюдает 1 запрос / 2 с (`MYDOC_RATE_LIMIT_INTERVAL_SEC=2.0`), single-flight + TTL-кэш справочников; лимит не ослаблялся.
