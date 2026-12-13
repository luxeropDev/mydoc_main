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

Полный реестр скриншотов — [docs/README_SCREENSHOTS.md](docs/README_SCREENSHOTS.md), отчёт и запуск на iPhone — [docs/IOS_TESTING_GUIDE.md](docs/IOS_TESTING_GUIDE.md).

### Android (Waydroid, Expo Go)

Реальные скриншоты Android (Waydroid, Expo Go), снятые 2026-12-13 после прохождения сценариев:

| Главная пациента | Свободные окна MyDoc | Запись создана в МИС |
| :---: | :---: | :---: |
| ![Главная](artifacts/qa/android/patient/02_patient_home_upcoming.png) | ![Окна](artifacts/qa/android/booking/03_booking_free_slots.png) | ![Успех](artifacts/qa/android/booking/05_booking_success_mydoc_305898.png) |

| Запись у врача | MyDoc AI: черновик | Протокол после перезапуска |
| :---: | :---: | :---: |
| ![Расписание](artifacts/qa/android/doctor/02_doctor_schedule_shows_booking_305898.png) | ![AI](artifacts/qa/android/ai/04_ai_draft_review_fields.png) | ![Протокол](artifacts/qa/android/ai/06_ai_applied_to_protocol.png) |

### iPhone (iOS, физическое устройство, Expo Go — synthetic/demo mode)

Реальные скриншоты с физического iPhone, запущенного через Expo Go в публичном synthetic/demo режиме (`MYDOC_MODE=synthetic`):

| Вход пациента | Вход врача | Главная пациента |
| :---: | :---: | :---: |
| ![Вход пациента](artifacts/qa/ios/screenshots/01_patient_login.jpg) | ![Вход врача](artifacts/qa/ios/screenshots/02_doctor_login.jpg) | ![Главная пациента](artifacts/qa/ios/screenshots/03_patient_home.jpg) |

| Выбор филиала (MD / MD - 2) | Онлайн-запись: услуги | Детали приёма |
| :---: | :---: | :---: |
| ![Выбор филиала](artifacts/qa/ios/screenshots/04_branch_selector.jpg) | ![Онлайн-запись](artifacts/qa/ios/screenshots/05_booking_services.jpg) | ![Детали приёма](artifacts/qa/ios/screenshots/06_appointment_details.jpg) |

| Анкета Smart Visit | Медицинская история | Медкарта: Smart Visit |
| :---: | :---: | :---: |
| ![Анкета Smart Visit](artifacts/qa/ios/screenshots/07_smart_visit_form.jpg) | ![Медицинская история](artifacts/qa/ios/screenshots/08_medical_history.jpg) | ![Медкарта Smart Visit](artifacts/qa/ios/screenshots/09_history_smart_visit.jpg) |

| Анализы (DEMO) | Документы (DEMO) | Фото и УЗИ (DEMO) |
| :---: | :---: | :---: |
| ![Анализы](artifacts/qa/ios/screenshots/10_labs.jpg) | ![Документы](artifacts/qa/ios/screenshots/11_documents.jpg) | ![Фото и УЗИ](artifacts/qa/ios/screenshots/12_photos_ultrasound.jpg) |

| Платежи и чеки (DEMO) | Бонусы (DEMO) | Профиль пациента |
| :---: | :---: | :---: |
| ![Платежи](artifacts/qa/ios/screenshots/13_payments.jpg) | ![Бонусы](artifacts/qa/ios/screenshots/14_bonuses.jpg) | ![Профиль пациента](artifacts/qa/ios/screenshots/15_patient_profile.jpg) |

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
5. Предоставляет локальный редактор протоколов врача (4 шаблона, статусы `draft / prepared / completed_local`, `sync_status=not_synced`) с честной маркировкой отсутствия синхронизации с МИС.
6. Добавляет **MyDoc AI — Protocol Assistant**: структурирование заметок врача в поля протокола (только черновик, проверка и подтверждение врачом).
7. Реализует локально разделы, которых нет в API v1.1: анализы, документы, фото/УЗИ, история платежей, бонусы, уведомления — с маркировкой `DEMO`/«локально».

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
- Просмотр реальных чеков (`GET /paymentchecks`) и локальных разделов с маркировкой `DEMO`: анализы, документы (включая завершённые врачом протоколы, PDF через системный диалог), фото/УЗИ, история платежей, бонусы (баланс отдельный для каждого филиала).
- Лента уведомлений в приложении: запись подтверждена/отменена/перенесена, готов протокол (WhatsApp из приложения не отправляется — помечено).
- Заполнение анкеты **Smart Visit** перед визитом.

---

## Возможности врача

- Профессиональный интерфейс в цветовой системе «Глубокая мята» (`#2F5D57`).
- Просмотр расписания выбранного дня (до 25.12.2026), статистики записей и графика смен (`/journal` + `/worktime`, время Asia/Almaty).
- Фильтрация расписания по дню и конкретному врачу филиала (`/users`, `/positions`, `/userpositions`).
- Карточка пациента: история обращений из MyDoc, локальные протоколы, «Анализы, документы, УЗИ».
- **MyDoc AI** в редакторе протокола: «AI: структурировать» → проверка полей → «Применить к протоколу».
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

## MyDoc AI — Protocol Assistant

Врач вставляет свободные заметки → backend (`AIProtocolService` → `LLMProvider`) получает от модели JSON по строгой схеме → проверяет его → приложение показывает **черновик** с бейджами «Создано с помощью AI» и «Черновик» → врач редактирует и отмечает поля → «Применить к протоколу» → протокол сохраняется локально.

- `POST /api/v1/ai/protocol/structure` (только роль `doctor`), `GET /api/v1/ai/status`.
- Провайдер по умолчанию — **локальный Ollama** (`qwen3.5:4b`): заметки не покидают сервер. Есть адаптеры Gemini и OpenAI-совместимый (`AI_PROVIDER`, ключ только в `backend/.env`).
- Защита: запрет диагнозов/назначений в промпте; строгая Pydantic-схема; каждое поле должно подтверждаться текстом врача (основы слов, все числа из исходника), дубли и фразы-намерения удаляются и попадают в `clarification_needed`; ИИН/телефоны во входе отклоняются; лимиты длины, таймаут, rate limit; ничего не сохраняется и не отправляется в MyDoc автоматически.
- Без настройки AI приложение работает: кнопка неактивна с пояснением, протокол заполняется вручную.

---

## Запись на приём

Сценарий онлайн-записи полностью работает с реальным MyDoc API:

1. Выбор клиники и филиала (`GET /api/v1/branches`).
2. Выбор услуги из доступных онлайн-услуг (`GET /api/v1/booking/services?branch_id=...`).
3. Выбор врача (`GET /api/v1/booking/staff?branch_id=...&service_ids=...`).
4. Получение реальных свободных дат и слотов (`GET /api/v1/booking/availability`).
5. Валидация данных пациента на backend и создание записи (`POST /api/v1/appointments`).
6. Подтверждение созданной записи номером из МИС MyDoc и обновление журнала (`GET /api/v1/journal`).

Повторная автоматическая отправка `POST /appointments` отключена, а экран подтверждения передаёт `Idempotency-Key`: повторное нажатие или повтор после сетевой ошибки вернёт исходный результат MyDoc, а не создаст дубль. Успех показывается только после ответа MyDoc с номером записи. Контрольная запись из приложения: **№305898** (15.12.2026, `MD`).

---

## Интеграция с MyDoc API

Полная актуальная матрица (endpoint, метод, назначение, фактический статус проверки) — [docs/API_INTEGRATION_MATRIX.md](docs/API_INTEGRATION_MATRIX.md). Кратко: справочники, онлайн-запись (`/bookingservices`, `/bookingstaff`, `/bookingavailability`, **POST `/appointments` — проверено вживую**), журнал, график, пациенты — реальный API; PATCH/DELETE записи — проверены на mock; `/patient-seeing` на тестовом подписчике отсутствует.

Централизованный `SerializedRateLimiter` на backend соблюдает официальное ограничение MyDoc API: **не более 1 запроса в 2 секунды** (`MYDOC_RATE_LIMIT_INTERVAL_SEC=2.0`).

### Режимы данных: `live` и `synthetic`

| `MYDOC_MODE` | Источник данных MyDoc | Где используется |
|---|---|---|
| `live` (по умолчанию) | Реальный MyDoc REST API v1.1 с токеном подписчика из `backend/.env` | Локальная разработка, Waydroid, LAN — **никогда не публикуется в интернет** |
| `synthetic` | Встроенный в BFF вымышленный MyDoc (`backend/app/integrations/synthetic_mydoc.py`): 2 филиала (id 2 и 19), врачи/пациенты с пометкой «(DEMO)», ИИН-заглушки; без сети и без токена | Публичная демонстрация жюри (`scripts/demo-public.sh`), QA-скриншоты `artifacts/qa/android-synthetic/` |

Публичный режим (`PUBLIC_DEMO=true`) **не запускается** без `MYDOC_MODE=synthetic`, с непустым `MYDOC_API_TOKEN`, с реальными `DEMO_PATIENT_ID/DEMO_DOCTOR_ID` или с БД разработчика `backend/data` — поэтому публичный URL физически не может обратиться к реальным пациентам. Записи в synthetic живут только в памяти процесса.

### Что реально работает и как проверено

| Функция | Источник | Статус проверки |
|---|---|---|
| Филиалы, услуги, врачи, свободные слоты, журнал, расписание врача, поиск пациентов | MyDoc API (`live`) / синтетика (`synthetic`) | live — Waydroid + API (13.12); synthetic — pytest + Waydroid (13.12) |
| Создание записи `POST /appointments` (Idempotency-Key, подтверждение только по id от МИС) | MyDoc API / синтетика | live — одна контрольная запись (13.12); synthetic — pytest + Waydroid |
| Отмена/перенос записи | MyDoc API | только mock-тесты и синтетика, вживую не вызывались |
| Протоколы, анализы, документы, фото/УЗИ, платежи и бонусы (DEMO), уведомления | Локальная SQLite BFF, помечены как локальные/DEMO | pytest + Waydroid; **в MyDoc не синхронизируются** |
| MyDoc AI (структурирование заметок врача) | Локальный Ollama (или облачный провайдер по ключу) | pytest с mock-провайдером; живой прогон — см. QA_REPORT |
| Осмотры `/patient-seeing` | MyDoc API | на тестовом подписчике метод отсутствует — показывается честное пустое состояние |
| iPhone | Expo Go | запущено на физическом iPhone через Expo Go (`MYDOC_MODE=synthetic`), 15 скриншотов в `artifacts/qa/ios/screenshots/` и в галерее README; также проверен `expo export --platform ios` ([IOS_TESTING_GUIDE](docs/IOS_TESTING_GUIDE.md)) |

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
- **Backend (BFF)**: Python ≥ 3.10 (проверено на 3.14), FastAPI, Pydantic v2, httpx, uvicorn, pytest.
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

## Синтетическое демо для тестировщика (без секретов и без реального MyDoc)

Всё ниже работает на **вымышленных данных** (`MYDOC_MODE=synthetic`): токен MyDoc, доступ к реальной МИС и файлы с машины разработчиков не нужны. Записи создаются только в памяти BFF и исчезают после остановки.

**Требования**

| | Arch Linux | Ubuntu 22.04/24.04 | macOS |
|---|---|---|---|
| Git, curl | `sudo pacman -S git curl` | `sudo apt install git curl` | Xcode Command Line Tools |
| Python ≥ 3.10 + venv | `sudo pacman -S python` | `sudo apt install python3 python3-venv` | `brew install python` |
| Node.js ≥ 22.13 (требование Expo SDK 58) | `sudo pacman -S nodejs npm` | **не из apt** (там Node 18): [nvm](https://github.com/nvm-sh/nvm) → `nvm install 22` | `brew install node@22` или nvm |
| Телефон/эмулятор | Expo Go (SDK 58) на телефоне, Android Emulator или iOS Simulator (только macOS) | | |
| Только для телефона вне вашей сети | `cloudflared` (`sudo pacman -S cloudflared`) | [пакет cloudflared](https://github.com/cloudflare/cloudflared/releases) | `brew install cloudflared` |

**1. Установка (один раз)**
```bash
git clone <URL-публичного-репозитория> mydoc && cd mydoc
python3 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt
(cd mobile && npm ci)                  # mobile/.npmrc уже содержит legacy-peer-deps=true
scripts/demo-public.sh init            # пароли демо-аккаунтов → ~/.config/mydoc-demo/public-demo.env
cat ~/.config/mydoc-demo/public-demo.env
```
`backend/.env` для синтетического демо не нужен.

**2. Запуск BFF** (синтетика + проверки безопасности; печатает `preflight OK`)
```bash
scripts/demo-public.sh local           # только 127.0.0.1:8001, без публикации в интернет
```

**3. Открыть приложение** (во втором терминале, из `mobile/`)

| Где | Команда | Дальше |
|---|---|---|
| Android Emulator (Android Studio) | `EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8001 npx expo start --clear` | клавиша `a` |
| iOS Simulator (macOS) | `EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 EXPO_PUBLIC_FORCE_API_BASE_URL=1 npx expo start --clear` | клавиша `i` |
| Waydroid / Android по USB | `adb reverse tcp:8001 tcp:8001 && adb reverse tcp:8081 tcp:8081`, затем `EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 EXPO_PUBLIC_FORCE_API_BASE_URL=1 npx expo start --localhost --clear` | `adb shell am start -a android.intent.action.VIEW -d exp://127.0.0.1:8081 host.exp.exponent` |
| Физический iPhone/Android | вместо шага 2: `scripts/demo-public.sh stop && scripts/demo-public.sh start` (HTTPS-туннель, URL записывается в `mobile/.env.local`), затем `npx expo start --tunnel --clear` | отсканировать QR (iPhone — камерой) |

**4. Сценарии.** Пациент: «Я — пациент» → `+7 777 788 88 88` → пароль `DEMO_PATIENT_PASSWORD` → **«Быстрый вход (Demo без регистрации)»** — без пароля (или пароль `DEMO_PATIENT_PASSWORD` → «Войти по паролю»). Врач: Профиль → «Переключиться в режим врача» → `+7 701 555 12 34` → `DEMO_DOCTOR_PASSWORD`. Филиал: плашка вверху экрана → MD (id 2) или MD-2 (id 19). Все люди и клиники помечены «(DEMO)».

**5. Скриншоты** сохраняйте вне Git или в `artifacts/qa/<платформа>-tester/`: Android `adb exec-out screencap -p > shot.png`, iOS Simulator `xcrun simctl io booted screenshot shot.png`, телефон — системные скриншоты. В синтетическом режиме реальных ФИО/ИИН/телефонов на экранах нет.

**6. Завершение:** `Ctrl+C` в терминале Metro, затем `scripts/demo-public.sh stop` (останавливает только свои процессы, публичный URL перестаёт работать).

Подробно, включая сценарий для жюри и действия при потере связи — [docs/DEMO_DEPLOYMENT_GUIDE.md](docs/DEMO_DEPLOYMENT_GUIDE.md).

---

## Быстрый запуск (режим `live`, нужен токен подписчика MyDoc)

### 1. Запуск Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Укажите MYDOC_API_TOKEN, demo-пароли, DEMO_PATIENT_ID и SESSION_SECRET в backend/.env
# Создание/перенос/отмена записей в реальной МИС выключены, пока не задано MYDOC_LIVE_WRITES_ENABLED=true
# По умолчанию — только loopback; для телефона в Wi-Fi укажите LAN-IP вместо 127.0.0.1 (не 0.0.0.0)
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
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
npm ci            # .npmrc уже содержит legacy-peer-deps=true
cp .env.example .env
# Укажите IP вашего компьютера в mobile/.env (например, http://192.168.1.42:8000)
npx expo start
```

> Почему `legacy-peer-deps`? В lockfile закреплён `react@19.3.0` (Expo SDK 58), а опциональный web-пакет `react-dom@19.3.1` объявляет peer `react@^19.3.1`. Без флага чистый `npm ci` падает с ERESOLVE. Флаг записан в `mobile/.npmrc`; версии ставятся строго по lockfile (проверено чистой установкой: `npm ci` → `tsc` → `expo-doctor` → `expo export`).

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
| `SESSION_SECRET` | Ключ подписи сессий (≥32 символов; обязателен в production) | — |
| `DEMO_PATIENT_ID` | Карта официального тестового пациента (проверяется по телефону) | — |
| `AI_ENABLED`, `AI_PROVIDER`, `AI_MODEL`, `AI_API_KEY` | MyDoc AI (по умолчанию выключен; `ollama` без ключа) | `false`, `ollama` |
| `MYDOC_MODE` | `live` — реальный MyDoc API; `synthetic` — вымышленные данные без сети | `live` |
| `MYDOC_LIVE_WRITES_ENABLED` | Разрешить запись в **реальную** МИС (POST/PATCH/DELETE); чтение работает всегда | `false` |
| `PUBLIC_DEMO` | BFF доступен из интернета: строгая проверка конфигурации при старте (см. выше) | `false` |
| `LOCAL_STORAGE_DIR` | Каталог локальной SQLite (создаётся автоматически, пустая БД при первом запуске) | `./data` |

### Mobile (`mobile/.env`)

| Переменная | Описание |
|---|---|
| `EXPO_PUBLIC_API_BASE_URL` | Адрес запущенного FastAPI BFF (например, `http://192.168.1.42:8000`) |

---

## Запуск Android

1. Запустите Waydroid или подключите Android-смартфон по USB (с включённой отладкой по USB).
2. Установите приложение **Expo Go** на Android.
3. Физическое устройство в Wi-Fi: `EXPO_PUBLIC_API_BASE_URL=http://<LAN-IP>:8000`. Waydroid/эмулятор без открытия портов: схема `adb reverse` из [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) (проверена 2026-12-13).
4. Выполните `cd mobile && npx expo start` и откройте проект в Expo Go.

---

## Запуск iOS

> Важно: на физическом iPhone адрес `localhost` (`127.0.0.1`) указывает на сам iPhone, а не на компьютер с запущенным FastAPI backend. Поэтому в `mobile/.env` обязательно указывать локальный IP компьютера в Wi-Fi сети (например, `http://192.168.1.42:8000`) или публичный URL туннеля.

1. Установите **Expo Go** из App Store на iPhone.
2. Сделайте backend доступным с iPhone: `--host <LAN-IP>` в одной Wi-Fi сети или HTTPS-туннель для BFF (`--tunnel` Expo пробрасывает только Metro). Для жюри — только синтетический публичный режим: `scripts/demo-public.sh start` (см. [DEMO_DEPLOYMENT_GUIDE](docs/DEMO_DEPLOYMENT_GUIDE.md)).
3. Запустите Expo с туннелем и адресом BFF:
   ```bash
   cd mobile
   EXPO_PUBLIC_API_BASE_URL=https://<адрес-BFF> npx expo start --tunnel
   ```
4. Отсканируйте QR-код камерой iPhone и откройте приложение в Expo Go.

Отчёт о запуске на физическом iPhone, готовые скриншоты и подробная инструкция по Expo Go приведены в [docs/IOS_TESTING_GUIDE.md](docs/IOS_TESTING_GUIDE.md).

---

## Демонстрационный режим

Официальный API MyDoc v1.1 не содержит методов мобильной авторизации пациента и врача. По согласованию с организаторами хакатона реализован явный **Demo Auth**:
- Выбор роли («Пациент» или «Врач») на стартовом экране без блокирующей первичной регистрации.
- Выдача подписанного `HMAC-SHA256` сессионного токена BFF с проверкой срока действия, роли и списка разрешённых филиалов.
- Тестовые данные настраиваются в `backend/.env` и не зашиты в мобильное приложение.

---

## Ограничения и неподдерживаемые функции

Полный перечень с цитатами организатора — [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md):
- **Авторизация** — Demo Auth на BFF (методов мобильного входа нет в API v1.1); вход врача по OTP не реализован.
- **Протоколы, анализы, документы, фото/УЗИ, бонусы, история платежей, уведомления** — локальная реализация (SQLite на BFF) с маркировкой; в МИС не отправляются. ЭЦП/печать MyDoc не имитируются; видео не воспроизводится.
- **`/patient-seeing`** отсутствует на тестовом подписчике — ничего не выдумывается.
- **Оплата Kaspi/WebKassa** не инициируется; показываются реальные чеки.
- **WhatsApp (Green API)** не подключён (нет учётных данных); серверный push в Expo Go Android недоступен — работают локальные напоминания.
- **AI**: `qwen3.5:4b` требует ~3 ГБ ОЗУ; на стенде 5.8 ГБ вместе с Waydroid UI-прогон AI выполнен с `granite4.2:3b`.
- **iOS** запущен на физическом iPhone через Expo Go в synthetic/demo режиме (получено 15 скриншотов основных экранов пациента и входа); полный проход врачебных и AI-сценариев на iPhone в рамках этой проверки не документировался.

---

## Безопасность и конфиденциальность

- Токен подписчика `MYDOC_API_TOKEN` хранится исключительно в `backend/.env` и никогда не попадает в код мобильного приложения.
- Все защищённые маршруты BFF требуют действительный сессионный токен (`Authorization: Bearer ...`), проверяют роль (`patient` / `doctor`), доступ к филиалу (`allowed_branch_ids`) и изоляцию данных пациента.
- Телефоны и ИИН маскируются в API-ответах и не выводятся в открытые логи.
- Smart Visit не использует LLM; MyDoc AI по умолчанию работает через локальный Ollama, ИИН/телефоны в заметках отклоняются, карточка пациента в AI не передаётся.
- Доступ к записям при отмене/переносе проверяется через `/journal?id=` (филиал + владелец), access-лог маскирует `phone/iin/fio`.
- Файлы `.env` и `backend/data/` (локальная SQLite) исключены из Git; публичная история готовится скриптом `scripts/sanitize-history.sh` (удаляет БД и кадры с ФИО из всех коммитов, заменяет исторический токен).
- Публичный BFF работает только в `MYDOC_MODE=synthetic` с отдельной БД — доступа к реальным пациентам нет.

---

## Команда

Команда **Without Testing Function** (MedTech Hackathon 2026, кейс MyDoc).

---

## Дорожная карта

1. Подключение официального API мобильной авторизации MyDoc (WhatsApp OTP / пароль) после его публикации.
2. Интеграция сохранения медицинских протоколов и получения шаблонов напрямую в МИС MyDoc.
3. Подключение разделов анализов, медиафайлов УЗИ, PDF-документов и бонусной программы по мере выхода новых методов API.
4. Расширение проверки на физическом iPhone на врачебные и AI-сценарии.

---

## Лицензия

Проект распространяется по лицензии MIT (см. [mobile/LICENSE](mobile/LICENSE)).


---
## Финальная реализация 2026-12-13
Документы: [QA_REPORT](docs/QA_REPORT.md) · [API matrix](docs/API_INTEGRATION_MATRIX.md) · [Traceability](docs/REQUIREMENTS_TRACEABILITY.md) · [Demo](docs/DEMO_GUIDE.md) · [Ограничения](docs/KNOWN_LIMITATIONS.md) · [SECURITY](docs/SECURITY.md) · [THREAT_MODEL](docs/THREAT_MODEL.md) · [DEPLOYMENT](docs/DEPLOYMENT.md) · [iOS](docs/IOS_TESTING_GUIDE.md) · [Отчёт](docs/FINAL_IMPLEMENTATION_REPORT.md).
`APP_ENV`: `development` | `demo` | `production` (неизвестное значение = production; в production demo-вход отключён).
Релиз: [DEMO_DEPLOYMENT_GUIDE](docs/DEMO_DEPLOYMENT_GUIDE.md) · [FINAL_RELEASE_CHECKLIST](docs/FINAL_RELEASE_CHECKLIST.md).
Проверки: `cd backend && .venv/bin/python -m pytest -q` (116 passed) · `cd mobile && npx tsc --noEmit` · `npx expo export --platform android|ios` · `npx expo-doctor` (20/20).
