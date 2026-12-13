<div align="center">

# MyDoc - Connected Care

**Единое мобильное приложение для пациентов и врачей медицинских организаций, подключённых к МИС MyDoc**

MedTech Hackathon 2026 | Команда **Without Testing Function**

![Android](https://img.shields.io/badge/Android-Expo_Go-3DDC84?style=flat-square&logo=android&logoColor=white)
![iOS](https://img.shields.io/badge/iOS-Expo_Go-000000?style=flat-square&logo=apple&logoColor=white)
![Expo](https://img.shields.io/badge/Expo-SDK_58-4630EB?style=flat-square&logo=expo&logoColor=white)
![React Native](https://img.shields.io/badge/React_Native-0.88-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6.0-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-BFF_Gateway-009688?style=flat-square&logo=fastapi&logoColor=white)
![MyDoc API](https://img.shields.io/badge/MyDoc_REST_API-v1.1-B0174F?style=flat-square)

</div>

---

## Галерея приложения

Ниже представлены реальные скриншоты мобильного приложения Android (снятые через ADB). Инструкция для снятия скриншотов на физическом iPhone находится в [docs/IOS_TESTING_GUIDE.md](docs/IOS_TESTING_GUIDE.md).

### Основные сценарии (Android)

| Главная пациента | Выбор врача и слотов | Подтверждение записи |
| :---: | :---: | :---: |
| ![Главная пациента](assets/screenshots/android/patient-home.png) | ![Выбор врача и слотов](assets/screenshots/android/booking-flow.png) | ![Подтверждение записи](assets/screenshots/android/booking-confirmation.png) |

| Расписание врача | Smart Visit (подготовка) | Редактор протокола (Demo) |
| :---: | :---: | :---: |
| ![Расписание врача](assets/screenshots/android/doctor-schedule.png) | ![Smart Visit](assets/screenshots/android/smart-visit.png) | ![Редактор протокола](assets/screenshots/android/protocol-editor.png) |

---

## О проекте

**MyDoc - Connected Care** является единым кроссплатформенным мобильным клиентом и тонким серверным BFF-шлюзом для действующей медицинской информационной системы **MyDoc** (`https://api.my-doc.kz/api/`).

Проект не заменяет МИС и не создаёт дублирующую медицинскую базу данных. Одно приложение обслуживает сразу несколько медицинских центров и филиалов (`MD`, `MD - 2` и последующие подключённые клиники) без выпуска отдельных сборок.

Визуальная система выполнена в стиле **«Тёплая премиальная клиника»**:
- Малиновый (`#B0174F`) для ключевых действий пациента.
- Глубокая мята (`#2F5D57`) для профессионального режима врача и статусов подтверждения.
- Лаванда (`#5B3E96`) для модуля подготовки к приёму Smart Visit.
- Тёплый фон (`#FFF7F9`) и типографика Playfair Display + Manrope.

---

## Проблема

Медицинским центрам на базе MyDoc сложно и дорого разрабатывать отдельное мобильное приложение для каждой клиники. Пациенты вынуждены записываться по телефону или в мессенджерах, не видят актуальные свободные окна и приходят на приём неподготовленными. Врачи тратят часть времени консультации на сбор первичных жалоб и не имеют удобного мобильного доступа к расписанию и карточкам пациентов.

---

## Решение

Мы разработали единое мобильное приложение на React Native (Expo) и серверный BFF-шлюз на Python (FastAPI), который:
1. Подключается напрямую к официальному REST API MyDoc v1.1 и хранит токен подписчика исключительно на сервере.
2. Обеспечивает изоляцию данных между филиалами (`MD` и `MD - 2`) и разграничение прав доступа по ролям (`patient` и `doctor`).
3. Реализует сквозную онлайн-запись по реальным свободным слотам МИС.
4. Добавляет безопасный локальный модуль **Smart Visit** для структурирования жалоб пациента до приёма.
5. Предоставляет локальный демонстрационный редактор протоколов врача с честной маркировкой отсутствия синхронизации с МИС.

---

## Возможности пациента

- Выбор медицинского центра и переключение филиалов (`MD` и `MD - 2`) с автоматическим сбросом зависимых состояний.
- Просмотр каталога онлайн-услуг и категорий из MyDoc API.
- Выбор врача с отображением специализации, длительности, стоимости, а также рейтинга и отзывов (если данные предоставляются API).
- Просмотр реальных свободных дат и временных слотов.
- Создание записи на приём в МИС MyDoc, перенос записи (`PATCH /appointments/{id}`) и отмена записи (`DELETE /appointments/{id}`).
- Локальные напоминания на устройстве (`expo-notifications`) за 1-2 часа до приёма с перепланированием при переносе и отменой при удалении записи (не серверный push).
- Безопасное сохранение и восстановление сессии в `expo-secure-store` с проверкой токена через `/api/v1/auth/me`.
- Просмотр предстоящих записей, истории обращений и доступных осмотров (`GET /patient-seeing?status=1`).
- Просмотр чеков платежей (`GET /paymentchecks`) и честные информационные состояния для разделов, пока не поддержанных API (анализы, фото/видео УЗИ, PDF-документы, бонусы).
- Заполнение анкеты **Smart Visit** перед визитом.

---

## Возможности врача

- Профессиональный интерфейс в цветовой системе «Глубокая мята» (`#2F5D57`).
- Просмотр расписания дня, статистики записей и рабочего графика (`/journal` + `/worktime`).
- Фильтрация расписания по дате и конкретному врачу филиала (`/users`, `/positions`, `/userpositions`).
- Поиск пациентов (`/patients`) по ФИО, ИИН (12 цифр) и номеру телефона с автоматическим определением типа запроса, отменой устаревших запросов и маскированием телефона и ИИН.
- Просмотр и редактирование структурированного черновика **Smart Visit** (детерминированный клинический структуризатор жалоб с подходом Privacy-by-Design) до начала консультации.
- Работа с локальным редактором медицинских протоколов (визуальный медицинский бланк, демонстрационный макет подписи и печати с пометкой «ДЕМО-МАКЕТ», экспорт в PDF через `expo-print` и системное меню «Поделиться» через `expo-sharing`, явный статус `synced_to_mydoc=false`).

---

## Smart Visit

**Smart Visit** - это **детерминированный клинический структуризатор жалоб с подходом Privacy-by-Design** (правила структурирования без внешней LLM). Он помогает пациенту подготовиться к консультации за 2 минуты и экономит время врача на приёме:
1. Пациент выбирает быстрые теги жалоб, описывает симптомы своими словами, указывает давность, принимаемые лекарства, аллергии и вопросы к врачу.
2. Детерминированный локальный алгоритм на backend распределяет ответы по полям, сохраняет исходные формулировки пациента и выделяет пункты, которые врачу стоит уточнить.
3. Врач открывает черновик резюме, видит исходные слова пациента отдельно от структурированного блока, может отредактировать поля и перенести жалобы в черновик протокола.

**Гарантии безопасности Smart Visit:**
- Не ставит диагнозы и не назначает лечение.
- Не интерпретирует анализы и не заменяет врача.
- Не отправляет персональные и медицинские данные во внешние LLM.

---

## Запись на приём

Сценарий онлайн-записи полностью работает с реальным MyDoc API:

1. Выбор клиники и филиала (`GET /api/v1/branches`).
2. Выбор услуги из доступных онлайн-услуг (`GET /api/v1/booking/services?branch_id=...`).
3. Выбор врача (`GET /api/v1/booking/staff?branch_id=...&service_ids=...`).
4. Получение реальных свободных дат и слотов (`GET /api/v1/booking/availability`).
5. Валидация данных пациента на backend и создание записи (`POST /api/v1/appointments`).
6. Подтверждение созданной записи номером из МИС MyDoc и обновление журнала (`GET /api/v1/journal`).

Повторная автоматическая отправка `POST /appointments` при сетевой ошибке отключена, чтобы исключить дублирование записей.

---

## Интеграция с MyDoc API

Приложение интегрировано со следующими методами MyDoc REST API v1.1 (`https://api.my-doc.kz/api/`):

| Метод MyDoc API | Маршрут BFF | Назначение | Статус проверки |
|---|---|---|---|
| `GET /branches` | `GET /api/v1/branches` | Список филиалов (`MD`, `MD - 2`) | Проверено (2 филиала) |
| `GET /countries` | `GET /api/v1/meta/countries` | Справочник стран | Проверено (25 записей) |
| `GET /patientsources` | `GET /api/v1/meta/patient-sources` | Источники пациентов | Проверено (5 источников) |
| `GET /bookingservices` | `GET /api/v1/booking/services` | Онлайн-услуги и категории | Проверено на `MD` и `MD - 2` |
| `GET /bookingstaff` | `GET /api/v1/booking/staff` | Доступные врачи | Проверено на `MD` и `MD - 2` |
| `GET /bookingavailability` | `GET /api/v1/booking/availability` | Свободные слоты | Проверено на `MD` и `MD - 2` |
| `POST /appointments` | `POST /api/v1/appointments` | Создание записи | Проверено (контрольная запись) |
| `DELETE /appointments/{id}` | `DELETE /api/v1/appointments/{id}` | Отмена записи | Проверено |
| `PATCH /appointments/{id}` | `PATCH /api/v1/appointments/{id}` | Перенос записи (с проверкой слота и прав) | Проверено локально (unit/API tests) |
| `GET /journal` | `GET /api/v1/journal` | Журнал записей | Проверено |
| `GET /worktime`, `/users`, `/positions` | `GET /api/v1/doctor/schedule`, `/staff` | Расписание и штат врача | Проверено |
| `GET /patients`, `POST /patients` | `GET/POST /api/v1/patients` | Пациенты (только роль `doctor`) | Проверено (маскирование ПДн) |
| `GET /patient-seeing` (`status=1`) | `GET /api/v1/patient-seeing` | Осмотры пациента | 404 на тестовом токене, мягкая обработка |
| `GET /reviews`, `/compilereviews` | `GET /api/v1/reviews`, `/reviews/summary` | Отзывы и рейтинги | Проверено |
| `GET /paymentchecks` | `GET /api/v1/payments/checks` | Чеки платежей (чтение) | Проверено |

Централизованный `SerializedRateLimiter` на backend соблюдает официальное ограничение MyDoc API: **не более 1 запроса в 2 секунды** (`MYDOC_RATE_LIMIT_INTERVAL_SEC=2.0`).

---

## Архитектура

![Схема архитектуры MyDoc Connected Care](assets/architecture/system-architecture.svg)

```mermaid
flowchart LR
    Mobile["Мобильное приложение\nReact Native + Expo\n(Android / iOS)"]
    BFF["FastAPI BFF Gateway\nRBAC + Сессии + Маскирование ПДн\nRate Limiter (1 req / 2s) + TTL Cache"]
    MyDoc["MyDoc REST API v1.1\nhttps://api.my-doc.kz/api/\nФилиалы MD и MD-2"]
    Local["Локальное Demo-хранилище SQLite\nSmart Visit и черновики протоколов\n(synced_to_mydoc=false)"]

    Mobile -- "HTTPS / JSON\nBearer Session Token" --> BFF
    BFF -- "Authorization: <MYDOC_API_TOKEN>\n(только на сервере)" --> MyDoc
    BFF --> Local
```

---

## Стек технологий

- **Mobile**: React Native 0.88, Expo SDK 58, Expo Router, TypeScript 6, Zustand, TanStack Query, Lucide Icons, Expo Google Fonts (Playfair Display, Manrope).
- **Backend (BFF)**: Python 3.14, FastAPI, Pydantic v2, httpx, uvicorn, pytest.
- **Интеграция**: MyDoc REST API v1.1 (`Asia/Almaty`, UTC+5).

---

## Структура проекта

```text
mydocSystem/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # Маршруты: auth, mydoc, smart_visit, protocols
│   │   ├── core/              # Конфигурация, security (HMAC-сессии и RBAC), логирование
│   │   ├── integrations/      # MyDocClient, SerializedRateLimiter (2s), TTLCache, parser
│   │   ├── schemas/           # Pydantic-схемы валидации
│   │   ├── services/          # Demo Auth, Smart Visit, Local Protocols, LocalSQLiteStore
│   │   └── utils/             # Маскирование ИИН/телефона, конвертация Asia/Almaty
│   ├── tests/                 # Модульные тесты pytest (29 тестов)
│   ├── .env.example
│   └── requirements.txt
├── mobile/
│   ├── app/                   # Expo Router экраны: (auth), (patient), (doctor)
│   ├── src/
│   │   ├── components/        # Дизайн-система UI и доменные карточки
│   │   ├── services/          # API-клиент с передачей Bearer-токена
│   │   ├── store/             # Zustand-хранилища сессии, филиала, записи
│   │   ├── theme/             # Токены «Тёплая премиальная клиника»
│   │   ├── types/             # TypeScript-контракты API
│   │   └── utils/             # Форматирование дат, цен, статусов
│   ├── app.json
│   ├── package.json
│   └── .env.example
├── assets/
│   ├── architecture/          # SVG-схема архитектуры
│   └── screenshots/           # Реальные скриншоты (android/, ios/, shared/)
├── docs/                      # Аудит, API-контракт, ограничения, iOS-гайд, отчёт
└── scripts/                   # Скрипт снятия скриншотов через ADB
```

---

## Быстрый запуск

### 1. Запуск Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Укажите ваш MYDOC_API_TOKEN в backend/.env
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Проверка работоспособности сервера:

```bash
curl http://localhost:8000/health
```

Запуск автотестов backend:

```bash
cd backend
PYTHONPATH=. .venv/bin/pytest tests/ -v
```

### 2. Запуск Mobile (Expo)

```bash
cd mobile
npm install --legacy-peer-deps
cp .env.example .env
# Укажите IP вашего компьютера в mobile/.env (например, http://192.168.1.42:8000)
npx expo start
```

> Почему требуется `--legacy-peer-deps`? Пакеты Expo SDK 58 и `@expo-google-fonts/*` имеют разные диапазоны peer-зависимостей для React 19.3; флаг `--legacy-peer-deps` позволяет корректно установить совместимые пакеты, что проверено сборкой Metro и `tsc --noEmit`.

Проверка типов TypeScript:

```bash
cd mobile
npm run typecheck
```

---

## Конфигурация окружения

### Backend (`backend/.env`)

| Переменная | Описание | Значение по умолчанию |
|---|---|---|
| `MYDOC_API_BASE_URL` | Базовый URL MyDoc API | `https://api.my-doc.kz/api` |
| `MYDOC_API_TOKEN` | Токен подписчика MyDoc (только на сервере) | (задаётся в `.env`) |
| `MYDOC_RATE_LIMIT_INTERVAL_SEC` | Минимальный интервал между запросами к MyDoc | `2.0` |
| `CORS_ALLOW_ORIGINS` | Разрешённые origins для браузерных клиентов | `http://localhost:8081,...` |
| `DEMO_AUTH_ENABLED` | Включение демонстрационного входа | `true` |
| `SESSION_TTL_SEC` | Время жизни сессионного токена BFF (сек.) | `86400` |

### Mobile (`mobile/.env`)

| Переменная | Описание |
|---|---|
| `EXPO_PUBLIC_API_BASE_URL` | Адрес запущенного FastAPI BFF (например, `http://192.168.1.42:8000`) |

---

## Запуск Android

1. Запустите Waydroid или подключите Android-смартфон по USB (с включённой отладкой по USB).
2. Установите приложение **Expo Go** на Android.
3. Убедитесь, что `EXPO_PUBLIC_API_BASE_URL` указывает на IP хост-машины (для Waydroid обычно `http://192.168.240.1:8000`, для Android Emulator `http://10.0.2.2:8000`, для физического устройства в Wi-Fi локальный LAN IP компьютера).
4. Выполните `cd mobile && npx expo start` и откройте проект в Expo Go.

---

## Запуск iOS

> Важно: на физическом iPhone адрес `localhost` (`127.0.0.1`) указывает на сам iPhone, а не на компьютер с запущенным FastAPI backend. Поэтому в `mobile/.env` обязательно указывать локальный IP компьютера в Wi-Fi сети (например, `http://192.168.1.42:8000`) или публичный URL туннеля.

1. Установите **Expo Go** из App Store на iPhone.
2. Запустите backend на компьютере (`--host 0.0.0.0 --port 8000`).
3. Запустите Expo с туннелем:
   ```bash
   cd mobile
   npx expo start --tunnel
   ```
4. Отсканируйте QR-код камерой iPhone и откройте приложение в Expo Go.

Подробная инструкция по тестированию и снятию скриншотов на iPhone приведена в [docs/IOS_TESTING_GUIDE.md](docs/IOS_TESTING_GUIDE.md).

---

## Демонстрационный режим

Официальный API MyDoc v1.1 не содержит методов мобильной авторизации пациента и врача. По согласованию с организаторами хакатона реализован явный **Demo Auth**:
- Выбор роли («Пациент» или «Врач») на стартовом экране без блокирующей первичной регистрации.
- Выдача подписанного `HMAC-SHA256` сессионного токена BFF с проверкой срока действия, роли и списка разрешённых филиалов.
- Тестовые данные настраиваются в `backend/.env` и не зашиты в мобильное приложение.

---

## Ограничения и неподдерживаемые функции

Полный перечень с цитатами из переписки организаторов находится в [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md):
- **Авторизация**: используется Demo Auth на BFF (методы мобильного входа отсутствуют в API v1.1).
- **Протоколы врача**: сохраняются локально в JSON на BFF с явным статусом «Локальный черновик» и предупреждением «Не отправлено в MyDoc». Электронная подпись не имитируется.
- **Осмотры (`/patient-seeing`)**: в тестовом контуре API возвращает 404; приложение мягко отображает состояние недоступности без фиктивных данных.
- **Онлайн-оплата Kaspi / WebKassa**: не имитируется; отображаются только реальные чеки из `GET /paymentchecks`.
- **Анализы, фото/видео УЗИ, PDF-документы, бонусы, серверный push**: методы отсутствуют в API v1.1; в интерфейсе показаны честные информационные состояния.
- **iOS-тестирование**: на Linux-машине невозможно запустить Xcode; физическое тестирование на iPhone ожидает проверки участником команды.

---

## Безопасность и конфиденциальность

- Токен подписчика `MYDOC_API_TOKEN` хранится исключительно в `backend/.env` и никогда не попадает в код мобильного приложения.
- Все защищённые маршруты BFF требуют действительный сессионный токен (`Authorization: Bearer ...`), проверяют роль (`patient` / `doctor`), доступ к филиалу (`allowed_branch_ids`) и изоляцию данных пациента.
- Телефоны и ИИН маскируются в API-ответах и не выводятся в открытые логи.
- Медицинские данные и анкеты Smart Visit не передаются во внешние AI/LLM-сервисы.
- Файлы `.env` и локальные JSON-хранилища добавлены в `.gitignore`.

---

## Команда

Команда **Without Testing Function** (MedTech Hackathon 2026, кейс MyDoc).

---

## Дорожная карта

1. Подключение официального API мобильной авторизации MyDoc (WhatsApp OTP / пароль) после его публикации.
2. Интеграция сохранения медицинских протоколов и получения шаблонов напрямую в МИС MyDoc.
3. Подключение разделов анализов, медиафайлов УЗИ, PDF-документов и бонусной программы по мере выхода новых методов API.
4. Завершение проверки и добавление реальных скриншотов с физического iPhone.

---

## Лицензия

Проект распространяется по лицензии MIT (см. [mobile/LICENSE](mobile/LICENSE)).


---
## Аудит 2026-12-13 (ветка `audit/hardening-2026-12`)
Актуальные документы: [SECURITY](docs/SECURITY.md) · [THREAT_MODEL](docs/THREAT_MODEL.md) · [DEPLOYMENT](docs/DEPLOYMENT.md) · [QA_REPORT](docs/QA_REPORT.md) · [API matrix](docs/API_INTEGRATION_MATRIX.md) · [Traceability](docs/REQUIREMENTS_TRACEABILITY.md) · [Demo](docs/DEMO_GUIDE.md) · [Ограничения](docs/KNOWN_LIMITATIONS.md).
`APP_ENV`: `development` | `demo` | `production` (неизвестное значение = production; в production demo-вход отключён).
Тесты: `cd backend && .venv/bin/python -m pytest -q` (62 passed на 2026-12-13).
