# MyDoc — Connected Care (MedTech Hackathon 2026)

Единая мобильная экосистема **MyDoc** для **iOS и Android**, объединяющая **пациента**, **врача** и **несколько филиалов клиники** в одном приложении с реальной интеграцией **MyDoc REST API v1.1** и дополнительной функцией **Smart Visit**.

---

## Проблема и решение

Сейчас MyDoc используется клиниками преимущественно через десктопную версию. Пациентам неудобно записываться и отслеживать визиты со смартфона, а врачи тратят первые минуты приёма на сбор первичных жалоб. Создавать отдельное приложение под каждый филиал нецелесообразно.

**MyDoc — Connected Care** решает это в одном кроссплатформенном React Native приложении:
- **Единое приложение для всех филиалов**: новые филиалы подключаются через `GET /branches` без пересборки приложения (поддержка `MD` и `MD-2` с полной изоляцией данных по `branch_id`).
- **Две роли в одном приложении**: Пациент и Врач с раздельными интерфейсами и правами доступа.
- **Реальная интеграция MyDoc REST API v1.1**: филиалы, онлайн-услуги, врачи, свободные даты и слоты, создание (`POST /appointments`) и отмена (`DELETE /appointments/{id}`) записей, журнал приёмов (`/journal`), пациенты (`/patients`), осмотры (`/patient-seeing?status=1`), рабочий график (`/worktime`), чеки (`/paymentchecks`).
- **Killer Feature — Smart Visit**: пациент до приёма заполняет короткую анкету, а врач видит структурированное резюме + исходные слова пациента, может отредактировать текст и в один клик перенести жалобы и анамнез в локальный редактор протокола.

---

## Архитектура и безопасность

```text
[React Native + Expo (iOS / Android)]
                │ HTTPS / JSON (без секретных токенов)
                ▼
[FastAPI Thin BFF Gateway (Python)]
   ├── Хранение MYDOC_API_TOKEN строго в ENV
   ├── Конфигурируемый Rate Limiter (1 req / 2s prod, ускоренный для теста)
   ├── TTL-кэширование справочников и редакция ПДн в логах
   ├── Проксирование и валидация MyDoc REST API v1.1 (https://api.my-doc.kz/api/)
   └── Локальное Demo-хранилище ТОЛЬКО для Smart Visit и черновиков протоколов
```

- Токен MyDoc **никогда** не хранится в мобильном приложении, в `EXPO_PUBLIC_*` или в GitHub.
- Все запросы к MyDoc передают `Authorization: <TOKEN>` (без префикса `Bearer`) и строго проверяют `IsSuccess` даже при HTTP 200.

---

## Технологический стек

- **Mobile**: React Native, Expo, TypeScript, Expo Router, TanStack Query, Zustand, React Hook Form, Zod, Lucide React Native, React Native Safe Area Context, React Native Reanimated, React Native Gesture Handler.
- **Backend**: Python 3, FastAPI, Pydantic v2, httpx, python-dotenv, pytest.

---

## Структура проекта

```text
mydocSystem/
  backend/
    app/
      api/v1/          # auth, mydoc, smart_visit, protocols
      core/            # config, structured logging (PII redaction), exceptions
      integrations/    # mydoc_client, rate_limiter, cache, response_parser
      schemas/         # Pydantic модели и строгая валидация
      services/        # auth, smart_visit, protocols, local_store
      utils/           # Asia/Almaty время, маскирование ИИН/телефона
      main.py
    tests/             # pytest suite
    requirements.txt
    .env.example
  mobile/
    app/
      (auth)/          # role-select, login (Demo Mode)
      (patient)/       # tabs: home, booking, history, profile + booking flow & Smart Visit
      (doctor)/        # tabs: schedule, patients, smart-visit, protocols, profile + editor & preview
      _layout.tsx
      index.tsx
    src/
      components/      # UI Design System + Domain Cards + BranchSelector
      services/        # Типизированный API клиент к FastAPI BFF
      store/           # Zustand (session, branch, booking)
      theme/           # Токены Premium Healthcare / Clinical Clarity
      types/           # TypeScript контракты
      utils/           # Форматирование KZT, минут, дат Asia/Almaty
    .env.example
  docs/
    REQUIREMENTS.md
    API_CONTRACT.md
    ARCHITECTURE.md
    IMPLEMENTATION_PLAN.md
    KNOWN_LIMITATIONS.md
    TEAM_WORKFLOW.md
```

---

## Запуск Backend (FastAPI)

1. Перейдите в папку `backend` и создайте `.env` на основе `.env.example`:
   ```bash
   cd backend
   cp .env.example .env
   ```
2. Укажите ваш тестовый токен подписчика в `backend/.env` (файл `.env` исключён из Git):
   ```env
   MYDOC_API_TOKEN=<ваш_токен_подписчика_MyDoc>
   MYDOC_RATE_LIMIT_INTERVAL_SEC=0.35
   ```
   > Для боевого токена MyDoc установите `MYDOC_RATE_LIMIT_INTERVAL_SEC=2.0`.
3. Создайте виртуальное окружение и установите зависимости:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Запустите сервер:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. Проверка работоспособности и тестов:
   ```bash
   curl http://localhost:8000/health
   PYTHONPATH=. pytest -v
   ```

---

## Запуск Mobile (Android и iOS через Expo Go)

1. Перейдите в папку `mobile` и установите зависимости:
   ```bash
   cd mobile
   npm install --legacy-peer-deps
   ```
2. Создайте `mobile/.env` из `mobile/.env.example`:
   ```bash
   cp .env.example .env
   ```
   Для реального смартфона (iPhone / Android) укажите LAN IP вашего компьютера или публичный URL backend:
   ```env
   EXPO_PUBLIC_API_BASE_URL=http://<ВАШ_LAN_IP>:8000
   ```
   > **Важно**: никогда не добавляйте `MYDOC_API_TOKEN` в `mobile/.env`!
3. Запуск для проверки на реальном iPhone и Android через **Expo Go**:
   ```bash
   npx expo start --tunnel
   ```
   - Отсканируйте QR-код на **iPhone** (через камеру / приложение **Expo Go**) или на **Android** (через **Expo Go**).
   - Во время демонстрации компьютер, backend и Expo tunnel должны оставаться запущенными.
4. Проверка типов TypeScript:
   ```bash
   npm run typecheck
   ```

---

## Demo Mode и известные ограничения

Подробный честный список ограничений см. в [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md):
- **Авторизация (Demo Mode)**: официальный API авторизации пациента/врача ещё не опубликован, поэтому используется Demo Auth Flow без обязательной первичной регистрации (с явной маркировкой `Demo Mode`).
- **Локальный протокол врача**: сохраняется локально на backend и всегда отображает баннер **«Локальный демонстрационный протокол — не отправлен в MyDoc»**.
- **Осмотры (`/patient-seeing`)**: всегда запрашиваются со строгим фильтром `status=1`.
- **Платежи**: отображаются только чеки (`GET /paymentchecks`) и информация об интеграциях Kaspi / WebKassa без имитации списания средств.

---

## Сценарий 3-минутной демонстрации

- **0:00 – 0:20**: Проблема (десктопная МИС, множество филиалов, время на сбор жалоб) и решение **MyDoc — Connected Care**.
- **0:20 – 1:10**: Вход пациента (Demo Mode) → выбор филиала `MD` (и переключение на `MD-2`) → выбор реальной услуги, врача, доступной даты и слота из MyDoc API → создание реальной записи `POST /appointments` → экран подтверждения с реальным ID записи.
- **1:10 – 1:50**: Переключение в режим врача → расписание из `/journal` и `/worktime` → открытие карточки пациента, истории обращений и доступных осмотров (`status=1`).
- **1:50 – 2:30**: **Smart Visit** — пациент заполняет анкету перед приёмом → врач открывает структурированный Smart Visit Brief, сверяет его с исходными ответами пациента и подтверждает.
- **2:30 – 3:00**: Переход из Smart Visit в редактор локального протокола → сохранение черновика и предпросмотр документа с честной маркировкой «Локальный демонстрационный протокол — не отправлен в MyDoc».
