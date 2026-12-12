# MyDoc — Connected Care: Architecture (ARCHITECTURE.md)

## 1. Общая архитектура

Приложение построено по схеме **Thin BFF (Backend-for-Frontend) + Cross-Platform Native Mobile Client**:

```mermaid
flowchart LR
    Mobile["React Native + Expo\n(iOS & Android)"] -->|HTTPS / JSON| BFF["FastAPI BFF Gateway\n(Python 3.x)"]
    BFF -->|Authorization: TOKEN\nRate-Limited Queue| MyDoc["MyDoc REST API v1.1\nhttps://api.my-doc.kz/api/"]
    BFF -->|Local JSON Store\nDemo Only| LocalStore["Local Demo Storage\n(Smart Visit & Draft Protocols)"]
```

### Почему выбрана такая архитектура
1. **Безопасность токена**: токен подписчика MyDoc открывает доступ к данным всей клиники. Он хранится исключительно в ENV backend-сервера и никогда не попадает в бандл React Native, `EXPO_PUBLIC_*` или ответы клиенту.
2. **Централизованный Rate Limiter**: MyDoc ограничивает частоту запросов (1 запрос / 2 сек в production, повышенный лимит на тесте). Единая сериализованная очередь на backend с TTL-кэшированием справочников (`branches`, `countries`, `patientsources`, `services`, `users`, `positions`) предотвращает 429-ошибки и снижает задержку.
3. **Честное разделение реальных и локальных данных**: реальные клинические и операционные данные (филиалы, услуги, врачи, слоты, записи, пациенты, осмотры `status=1`) идут напрямую из MyDoc API без создания дублирующей МИС. Локальное JSON-хранилище на backend используется **только** для функций, отсутствующих в API v1.1: Smart Visit анкет/резюме и локальных черновиков протоколов врача.
4. **Единая мобильная кодовая база**: Expo Router + TypeScript позволяет запускать одно приложение на Android и iOS (через Expo Go `--tunnel`), разделяя экраны пациента и врача через маршруты `(patient)` и `(doctor)`.

---

## 2. Структура проекта

```text
mydocSystem/
  backend/
    app/
      api/v1/            # FastAPI роутеры (auth, branches, booking, appointments, journal, patients, doctor, smart_visit, protocols)
      core/              # config.py (ENV), logging.py (redaction), exceptions.py
      integrations/      # mydoc_client.py, rate_limiter.py, cache.py, response_parser.py
      middleware/        # request_id, structured logging
      schemas/           # Pydantic модели запросов/ответов
      services/          # booking_service, doctor_service, smart_visit_service, protocol_service, auth_service
      utils/             # timezone (Asia/Almaty), phone/iin validation & masking
      main.py            # Точка входа FastAPI + CORS + error handlers
    tests/               # pytest unit & integration tests
    requirements.txt
    .env.example
  mobile/
    app/                 # Expo Router file-based routes
      (auth)/            # role-select, login
      (patient)/         # (tabs): home, booking, history, profile + stack screens (smart-visit, appointment-detail, doctor-profile, etc.)
      (doctor)/          # (tabs): dashboard/schedule, patients, smart-visit, protocols, profile + stack screens (patient-card, protocol-editor, protocol-preview, brief-detail)
      index.tsx          # Splash & session redirect
      _layout.tsx        # Providers (QueryClient, SafeArea, GestureHandler, StatusBar)
    src/
      components/ui/     # Переиспользуемые UI-компоненты дизайн-системы
      components/domain/ # BranchSelector, DoctorCard, ServiceCard, AppointmentCard, DateSelector, TimeSlotSelector
      features/          # Модули по доменам (auth, booking, smart-visit, protocols, branches)
      services/          # Типизированный API-клиент к FastAPI BFF
      store/             # Zustand stores (sessionStore, branchStore, bookingStore)
      theme/             # Дизайн-токены (colors, typography, spacing, radii)
      types/             # Общие TypeScript типы
      utils/             # Форматирование дат (Asia/Almaty), валидация, маскирование ИИН
  docs/
    REQUIREMENTS.md
    API_CONTRACT.md
    ARCHITECTURE.md
    IMPLEMENTATION_PLAN.md
    KNOWN_LIMITATIONS.md
    TEAM_WORKFLOW.md
```

---

## 3. Управление состоянием (Mobile)

- **TanStack Query**: все серверные данные (филиалы, услуги, врачи, слоты, журнал записей, осмотры, пациенты, расписание врача, Smart Visit, протоколы).
  - Query keys строго включают `branchId` (например, `['booking-services', branchId]`), чтобы исключить смешивание данных разных филиалов.
  - После `POST /appointments` и `DELETE /appointments/{id}` инвалидируются ключи `['journal']`, `['booking-availability']`, `['doctor-schedule']`.
  - Персональные данные пациентов имеют короткий `staleTime` и не сохраняются в незашифрованный AsyncStorage.
- **Zustand**: только клиентское состояние:
  - `sessionStore`: роль (`patient` | `doctor`), метаданные demo-сессии, привязанный `patientId` / `doctorId`.
  - `branchStore`: выбранный филиал (`selectedBranch`). При смене филиала автоматически вызывается `bookingStore.reset()`.
  - `bookingStore`: шаги визарда онлайн-записи (категория, услуга, врач, дата, выбранный слот).

---

## 4. Безопасность и защита ПДн

1. **Секреты**: `MYDOC_API_TOKEN` и пароли demo-учёток хранятся только в `.env` на backend (`.env` в `.gitignore`).
2. **Редакция логов**: structured logging на backend маскирует поля `Authorization`, `password`, `iin`, `cl_iin`, `phone`, `cl_phone`, `token`.
3. **Принцип минимальных данных**: полный ИИН не отображается в списках и шапках (маскируется как `900515******`), не сохраняется в открытом локальном кэше.
4. **Безопасность Smart Visit**: резюме формируется детерминированным структурированием исходных ответов пациента без передачи ПДн внешним LLM, без постановки диагнозов и без назначения лекарств. Врач всегда видит исходные ответы и может редактировать текст.
5. **Безопасность мутаций**: `POST /appointments` не ретраится автоматически (чтобы исключить дубли записей), UI блокирует повторное нажатие кнопки во время отправки.
