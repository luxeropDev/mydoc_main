# MyDoc — Connected Care: Implementation Plan (IMPLEMENTATION_PLAN.md)

## Этапы реализации и критерии завершения (Definition of Done по фазам)

### Phase 1 — Audit & Documentation (Завершено)
- Изучен `MEDTECH_HACKATHON_MYDOC_FULL.md` (положение, гайд, ТЗ, API v1.1, ответы организаторов).
- Проверено окружение (Node v26.15.0, npm 12.2.3, Python 3.14.10, `ensurepip`, Git 2.56.1).
- Созданы `REQUIREMENTS.md`, `API_CONTRACT.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `KNOWN_LIMITATIONS.md`, `TEAM_WORKFLOW.md`.

### Phase 2 — Foundation (Backend + Mobile)
- Инициализация Python venv и FastAPI приложения (`backend/`).
- Настройка `.env.example`, `.gitignore`, structured logging, error handling.
- Инициализация Expo + TypeScript + Expo Router (`mobile/`), установка зависимостей (`@tanstack/react-query`, `zustand`, `react-hook-form`, `zod`, `lucide-react-native`, `react-native-safe-area-context`, `react-native-reanimated`, `react-native-gesture-handler`, `expo-secure-store`).
- Создание дизайн-токенов (`src/theme/`) и базовых UI-компонентов (`src/components/ui/`).
- **Критерий завершения**: `uvicorn` запускается и отвечает на `GET /health`; `npx tsc --noEmit` в `mobile/` проходит без ошибок.

### Phase 3 — MyDoc API Integration & Backend Services
- Централизованный `MyDocClient` + сериализованный конфигурируемый `RateLimiter` + TTL-кэш справочников.
- Строгий парсер конверта `{IsSuccess, Error, Data, Pagination}` с маппингом HTTP и бизнес-ошибок.
- Реализация эндпоинтов: `branches`, `countries`, `patient-sources`, `booking/services`, `booking/staff`, `booking/availability`, `appointments` (create/cancel/reschedule), `journal`, `patients`, `patient-seeing` (`status=1`), `doctor/schedule`, `doctor/staff`, `payments/checks`.
- Реализация локальных сервисов: `demo-auth`, `smart-visit` (анкета → структурированное резюме), `protocols` (черновики, предпросмотр, статус, флаг `synced_to_mydoc: false`).
- Unit-тесты `pytest` (парсер, rate limiter, валидация, маппинг ошибок, Smart Visit, протоколы).
- **Критерий завершения**: все тесты `pytest` проходят; живой smoke-test против MyDoc API (при наличии токена в `.env`) подтверждает загрузку филиалов и справочников.

### Phase 4 — Patient Experience (P0 + P1)
- Общие экраны: Splash, Выбор роли, Вход (Demo Auth), Выбор филиала (MD / MD-2).
- Навигация пациента (4 таба: Главная, Запись, История, Профиль).
- Главная пациента (филиал, ближайшая запись, быстрый вход в запись, Smart Visit, события).
- Полный 9-шаговый Booking Flow (филиал → категория → услуга → врач + профиль врача → дата → свободные слоты → данные пациента при необходимости → подтверждение → успешная запись с реальным ID).
- История (предстоящие / прошлые записи из `/journal`, детали приёма, отмена записи, медицинские осмотры `/patient-seeing?status=1`, честное разделение MyDoc vs Demo).
- Профиль пациента (данные, смена филиала, настройки уведомлений, раздел платежей/чеков, выход).
- Smart Visit пациента (анкета подготовки к визиту + экран сформированного резюме).
- **Критерий завершения**: проходятся сценарии A (запись), B (смена филиала MD ↔ MD-2), D (часть пациента), E (ошибки/пустые слоты).

### Phase 5 — Doctor Experience (P0 + P1)
- Навигация врача (5 табов: Расписание, Пациенты, Smart Visit, Протоколы, Профиль).
- Расписание врача (выбор дня/недели, записи из `/journal`, статусы, фильтр по филиалу, привязка к врачу).
- Список пациентов + поиск + карточка пациента (ФИО, дата рождения, маскированный ИИН, история визитов, осмотры `status=1`).
- Smart Visit Brief для врача (исходные ответы пациента + структурированное резюме + редактирование + подтверждение + кнопка «Перейти к протоколу»).
- Редактор локального протокола + предпросмотр + список локальных протоколов с обязательной плашкой «Локальный демонстрационный протокол — не отправлен в MyDoc».
- **Критерий завершения**: проходятся сценарии C (врач) и D (врачебная часть Smart Visit).

### Phase 6 — Polish, Tests & Final Validation
- Проверка всех состояний (loading skeletons, empty states, error states с retry, keyboard handling, safe areas).
- Проверка `npx tsc --noEmit`, unit-тесты mobile (`jest`/`vitest` или `tsx` test runner) и `pytest` backend.
- Финальный `README.md` с инструкциями Android, iOS (`npx expo start --tunnel`), ENV, Demo Mode и 3-минутным сценарием демонстрации.
