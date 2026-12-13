# REQUIREMENTS_TRACEABILITY.md
_Дата: 2026-12-13._

| Требование | Реализация | Статус | Доказательство | Что осталось |
|---|---|---|---|---|
| Единое приложение пациент+врач | Expo Router, роли (auth)/(patient)/(doctor) | VERIFIED | Waydroid: оба кабинета | — |
| Несколько организаций/филиалов | Переключатель филиалов, `allowed_branch_ids` | PARTIALLY VERIFIED | 2 филиала у подписчика (по отчётам); тесты на 2 филиала (mock) | Организации ≠ филиалы; тест реальной 2-й клиники невозможен |
| Авторизация | Demo-auth, подписанные сессии | MOCK / NOT SUPPORTED BY API | тесты security | Реальный auth MyDoc |
| Запись на приём | Услуги→врач→окна→подтверждение | PARTIALLY VERIFIED | Live read-only до подтверждения; POST — mock | BLOCKED: нужен `DEMO_PATIENT_ID` |
| Расписание врача | `/doctor/schedule` | VERIFIED (read) | `14-doctor-schedule.png` | — |
| Поиск/карточка пациента | `/patients` | VERIFIED (список) | Waydroid (скриншот удалён из-за ПДн) | Карточка в Waydroid не пройдена |
| Протоколы | Локальный редактор SQLite | MOCK (локально) | `17-doctor-protocols.png` | NOT SUPPORTED BY API (синхронизация в МИС) |
| Smart Visit | Локально, детерминированно | MOCK (локально) | тесты изоляции | Не медицинский ИИ |
| Анализы/документы/фото | Информационные заглушки | NOT SUPPORTED BY API | — | — |
| Платежи | Чтение `/paymentchecks` | PARTIALLY VERIFIED (mock) | `test_security_p0.py` | Оплата не имитируется |
| Уведомления | Локальные напоминания | IMPLEMENTED, NOT VERIFIED | — | Серверного push нет |
| Android | Expo Go в Waydroid | VERIFIED (dev-режим) | скриншоты | Не release-APK |
| iOS | Конфиг, экспорт | PARTIALLY VERIFIED | `expo config`, export | Simulator/устройство не подтверждены |
