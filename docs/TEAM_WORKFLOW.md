# Командный рабочий процесс (TEAM_WORKFLOW.md)

Команда из 3 человек работает параллельно, не создавая конфликтующих реализаций одних и тех же экранов.

## 1. Распределение ролей и границ модулей

| Участник | Зона ответственности | Границы файлов / каталогов |
|---|---|---|
| **Tech Lead** | Архитектура, backend FastAPI, интеграция MyDoc API, rate limiter, безопасность, общие типы, навигационный каркас, код-ревью и финальная сборка | `backend/**`, `mobile/src/services/**`, `mobile/src/store/**`, `mobile/src/types/**`, `mobile/app/_layout.tsx` |
| **Teammate 2 (iOS & QA)** | Проверка на реальном iPhone через Expo Go (`--tunnel`), Android-проверка, Safe Areas, клавиатура, визуальные дефекты, smoke-тесты сценариев A–E, сборка чек-листа | `docs/KNOWN_LIMITATIONS.md`, `mobile/app.json`, баг-фиксы layout/safe-area в `mobile/app/**` |
| **Teammate 3 (UI & Patient/Smart Visit)** | Дизайн-компоненты, карточки врачей и услуг, экраны пациента, Smart Visit UI, README и сценарий 3-минутной демонстрации | `mobile/src/components/**`, `mobile/src/theme/**`, `mobile/app/(patient)/**`, `README.md` |

## 2. Правила Git и веток
- `main` — всегда стабильная, запускаемая ветка для демонстрации.
- Рабочие ветки:
  - `feat/backend-mydoc-api`
  - `feat/patient-booking-ui`
  - `feat/doctor-workspace`
  - `feat/smart-visit`
  - `fix/ios-safe-areas`
- Коммиты в формате Conventional Commits: `feat(booking): ...`, `fix(ios): ...`, `docs: ...`, `test(backend): ...`.
- **Запрещено** коммитить `.env`, API-токены, пароли и реальные данные пациентов.

## 3. Общие компоненты (не дублировать!)
Все экраны обязаны использовать единые компоненты из:
- `mobile/src/theme/tokens.ts` (цвета, шрифты, отступы, радиусы).
- `mobile/src/components/ui/` (`Button`, `IconButton`, `Input`, `SearchField`, `Card`, `SectionHeader`, `Avatar`, `Badge`, `StatusPill`, `EmptyState`, `ErrorState`, `LoadingSkeleton`, `ModalSheet`).
- `mobile/src/components/domain/` (`BranchSelector`, `DoctorCard`, `ServiceCard`, `AppointmentCard`, `DateSelector`, `TimeSlotSelector`).

## 4. Порядок интеграции
1. Tech Lead фиксирует контракты в `backend/app/schemas/` и `mobile/src/types/api.ts`.
2. После зелёного `pytest` (backend) и `tsc --noEmit` (mobile) ветки вливаются в `main` через Pull Request с проверкой 1 ревьюера.
3. Перед каждым демо-прогоном Teammate 2 прогоняет smoke-тесты A–E на реальном iPhone и Android.
