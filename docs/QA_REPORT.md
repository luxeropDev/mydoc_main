# QA_REPORT.md

_Дата проверки: 2026-12-13, ветка `audit/hardening-2026-12`. Android 13 (Waydroid), Expo Go, Expo SDK 58._

## Статусы
VERIFIED · PARTIALLY VERIFIED · IMPLEMENTED, NOT VERIFIED · MOCK · NOT IMPLEMENTED · BLOCKED · NOT SUPPORTED BY API

## Автоматические проверки
| Проверка | Результат | Количество | Доказательство |
|---|---|---:|---|
| Backend pytest до аудита | PASS | 37 | запуск `.venv/bin/python -m pytest` в начале работы |
| Backend pytest после аудита | PASS | 62 passed, 0 failed, 0 skipped | тот же запуск; +21 `test_security_regression.py`, +4 `test_booking_flow.py` |
| Изменённое ожидание в старом тесте | 1 | 1 | `test_demo_auth_strict_validation`: пустой пароль теперь 401 (раньше 422 — oracle существования аккаунта) |
| SQLite `PRAGMA integrity_check` (локальная БД) | ok | 1 | `sqlite3` (содержимое не выводилось) |
| `tsc --noEmit` (mobile) | PASS | 0 ошибок | запуск после правок |
| `expo export --platform android` | PASS | 1 bundle (hbc 7.2 MB) | запуск до и после правок mobile |
| `expo export --platform ios` | PASS (bundle .hbc создан) | 1 | запуск 2026-12-13 |
| `expo-doctor` | **1 check failed**: `app.json` поле `splash` не разрешено схемой SDK 58 (предупреждение конфигурации, сборка не ломается; не исправлялось) | 1 | вывод `npx expo-doctor` |
| Mobile unit-тесты | NOT IMPLEMENTED | 0 | тестовой инфраструктуры нет (не добавлялась, чтобы не менять SDK-зависимости) |

## Runtime: Waydroid (реальный запуск)
- Android 13 (`ro.build.version.release=13`), Waydroid session запущена в этой сессии, Expo Go (`host.exp.exponent`) уже был установлен.
- Backend: `APP_ENV=demo`, `127.0.0.1:8082`; Metro `:8081`.
- **Сеть.** Хостовый firewall пропускает из контейнера только порт 8081 (проверено `nc`: 8081 открыт, 8000/8082 на `192.168.240.1` — нет). Firewall не менялся. Решение: `adb reverse tcp:8082 tcp:8082` + `EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8082 EXPO_PUBLIC_FORCE_API_BASE_URL=1` (новая опция в `mobile/src/services/api.ts`).
- Сторонний процесс на `127.0.0.1:8000` уже слушал порт (не мой, не трогался).
- При старте Android показал системный диалог «Произошла внутренняя ошибка» (crash системного процесса до запуска приложения, по logcat — вне приложения); закрыт, приложение работает.

| Сценарий | Статус | Доказательство |
|---|---|---|
| Запуск, выбор роли | VERIFIED | скриншот во время сессии (не сохранён) |
| Вход пациента (quick_demo, env=demo) | VERIFIED | `artifacts/qa/android/03-login.png`, `06-patient-home.png`, запись в backend-логе |
| Каталог услуг, врачи, свободные окна (реальный read-only MyDoc через BFF) | VERIFIED | `07-booking.png`, `08-doctors.png`, `09-slots.png` |
| Экран подтверждения | PARTIALLY VERIFIED | `10-booking-confirm.png`: кнопка корректно заблокирована |
| **Создание записи** | **BLOCKED** | `DEMO_PATIENT_ID` пуст: нет согласованного синтетического пациента. Не выдумывался. Логика проверена только на mock (`test_booking_flow.py`) |
| Профиль, logout, смена пользователя | VERIFIED | `11-patient-profile.png`, `12-after-logout.png`, `13-doctor-login.png` |
| Вход врача, расписание (реальный `/journal`+`/worktime`) | VERIFIED | `14-doctor-schedule.png` (только ID пациентов) |
| Вкладка «Пациенты» | VERIFIED (открывается, данные приходят) | скриншот **удалён**: содержал ФИО/ДР/часть ИИН из тестового подписчика MyDoc, происхождение (синтетика?) не подтверждено |
| Smart Visit (список) | VERIFIED (открывается) | скриншот не сохранён: показывает записи из ранее существовавшей локальной БД, не классифицированной как синтетика |
| Протоколы (список, маркировка «не отправлено в MyDoc») | VERIFIED | `17-doctor-protocols.png` |
| Карточка пациента, создание/сохранение протокола, переоткрытие | NOT VERIFIED в Waydroid | не пройдено в этой сессии |
| Истечение сессии, офлайн, пустые списки | NOT VERIFIED в Waydroid | покрыто только backend-тестами (`SESSION_EXPIRED`, `SESSION_REVOKED`) |

Backend-лог Waydroid-прогона: 19×200, 8×403 (ожидаемые отказы для непривязанного пациента), 0×5xx; токены и Authorization в логе не найдены (grep).

## Живой MyDoc API
Выполнялись только read-only GET (через приложение). Мутирующие запросы (POST/PATCH/DELETE) **не выполнялись**. Утверждение в `KNOWN_LIMITATIONS.md` о создании/отмене записи #305691 — историческое, в этом аудите **не воспроизведено** (IMPLEMENTED, NOT VERIFIED в рамках аудита).

## iOS (уровни проверки)
| Уровень | Статус |
|---|---|
| iOS config (`bundleIdentifier=kz.mydoc.connectedcare`, SDK 58) | VERIFIED (`expo config`) |
| iOS JS bundle export | VERIFIED |
| iOS Simulator | NOT TESTED (Linux) |
| Физический iPhone | не подтверждено аудитом (заявлено в старом отчёте, см. KNOWN_LIMITATIONS.md) |

## Не выполнено в этом аудите
Мобильные unit-тесты; пагинация/размер ответа клиента MyDoc; отзыв всех сессий и лимит активных сессий; автоматическая очистка legacy JSON; защита от подмены записи другого филиала врачом в PATCH/DELETE; профилирование производительности; живые 409/422 ответы MyDoc.
