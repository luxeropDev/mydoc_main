# DEMO_DEPLOYMENT_GUIDE — публичная демонстрация для жюри (Expo Go на iPhone / Android)

> Телефон жюри получает **JS-бандл через Metro tunnel**, а **данные — через отдельный HTTPS-туннель к BFF**.
> Это два разных туннеля. Доступность Metro **ничего не говорит** о доступности BFF.

```
iPhone (Expo Go) ──JS bundle──▶ *.exp.direct (`npx expo start --tunnel`) ──▶ Metro :8081 (ноутбук)
        │
        └── fetch() HTTPS ──▶ https://<random>.trycloudflare.com ──▶ cloudflared (исходящее соединение)
                                                                    └─▶ BFF 127.0.0.1:8001, MYDOC_MODE=synthetic
                                                                        (вымышленный MyDoc внутри процесса, без сети)
```

## 0. Модель безопасности публичного режима

**Публичный BFF не может обратиться к реальным пациентам.** Это обеспечивает не пароль и не случайный URL, а изоляция данных:

| Мера | Где проверяется |
|---|---|
| `MYDOC_MODE=synthetic`: MyDoc заменён вымышленными данными внутри BFF, сетевой клиент MyDoc даже не создаётся | `PUBLIC_DEMO` не стартует иначе (`backend/app/core/security.py`); тест `test_synthetic_mode_never_builds_real_client` |
| `MYDOC_API_TOKEN` пуст | старт падает, если токен задан |
| Свой `SESSION_SECRET` демо (`DEMO_SESSION_SECRET`), не из `backend/.env` | сессии жюри недействительны на live-BFF той же машины |
| `MYDOC_LIVE_WRITES_ENABLED=false` (и по умолчанию везде) | даже в режиме `live` POST/PATCH/DELETE к реальной МИС отклоняются до отправки |
| `DEMO_PATIENT_ID`/`DEMO_DOCTOR_ID` пусты (реальные ID МИС) | старт падает |
| Отдельная SQLite `~/.local/share/mydoc-demo/data` (в `backend/data` могут быть реальные локальные протоколы) | старт падает, если `LOCAL_STORAGE_DIR` = `backend/data` |
| Вход без пароля разрешён только потому, что данные синтетические; `/docs` закрыт, пароли ≥12 символов и не дефолтные, сильный `SESSION_SECRET`, без `CORS=*` | старт падает |
| Preflight скрипта **до** запуска туннеля: `/docs`=404, вход с чужим телефоном=401, филиалы помечены `DEMO` | иначе туннель не запускается |
| Только loopback `127.0.0.1:8001`, входящие порты не открываются, firewall не трогается | `cloudflared` делает исходящее соединение |
| `/health` отдаёт только `{"status":"ok","service":…}` | тест `test_health_exposes_no_configuration` |
| Блокировка подбора пароля: 5 ошибок на (IP клиента, телефон); IP берётся из `X-Forwarded-For` только от локального `cloudflared` | `--proxy-headers --forwarded-allow-ips 127.0.0.1` |

Синтетический набор: филиалы **MD (id 2)** и **MD-2 (id 19)**, врачи и пациенты с пометкой «(DEMO)», ИИН `000000000000`. Пациент жюри — «Айгерим Нурланова (DEMO)», id 900001. Записи создаются только в памяти процесса и пропадают после перезапуска BFF; реальные записи в МИС не создаются.

**Честное ограничение UI:** экран успеха записи говорит «подтверждена сервером МИС MyDoc», а записи показаны с меткой «В МИС MyDoc». В публичном режиме «МИС» — это синтетический MyDoc внутри BFF. Названия филиалов и людей помечены «(DEMO)». Скажите об этом жюри.

**Порт.** На машине разработчика `127.0.0.1:8000` занят другим проектом (Docker). Поэтому BFF работает на **8001**, а скрипт не стартует, если порт занят: иначе наружу ушёл бы чужой сервис.

**Ограничения Quick Tunnel:** это не production. URL случайный и меняется при каждом перезапуске, SLA нет. Для постоянного адреса — VPS с HTTPS-прокси (Caddy/nginx → `127.0.0.1:8001`) или именованный Cloudflare Tunnel с доменом.

## 1. Подготовка (один раз)

```bash
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
# backend/.env для синтетического демо НЕ нужен (токен MyDoc тоже)
cd ../mobile && npm ci      # mobile/.npmrc уже содержит legacy-peer-deps=true
cd .. && scripts/demo-public.sh init   # пароли жюри + отдельный DEMO_SESSION_SECRET → ~/.config/mydoc-demo/public-demo.env (chmod 600)
```
`cloudflared`: `sudo pacman -S cloudflared` или официальный бинарник с https://github.com/cloudflare/cloudflared/releases (сверить SHA256 из release notes) в `~/.local/share/mydoc-demo/bin/cloudflared`.

## 2. Локальная проверка без публикации

```bash
scripts/demo-public.sh local     # синтетический BFF + preflight, только 127.0.0.1:8001, без туннеля
scripts/demo-public.sh status
scripts/demo-public.sh stop
```

## 3. Публичный запуск

```bash
scripts/demo-public.sh start
```
1. BFF стартует с `APP_ENV=demo PUBLIC_DEMO=true MYDOC_MODE=synthetic MYDOC_API_TOKEN= DEMO_PATIENT_ID= DEMO_DOCTOR_ID= LOCAL_STORAGE_DIR=~/.local/share/mydoc-demo/data DEMO_QUICK_LOGIN_ENABLED=false API_DOCS_ENABLED=false MYDOC_LIVE_WRITES_ENABLED=false SESSION_SECRET=$DEMO_SESSION_SECRET`.
2. Выполняется preflight; если он провален, BFF останавливается, туннель **не** запускается.
3. Запускается `cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8001`; URL берётся из лога.
4. Скрипт ждёт ответа `/health` **по публичному HTTPS** и только потом печатает URL.
5. URL записывается в `mobile/.env.local` (в `.gitignore`, перекрывает `mobile/.env`).

Проверка:
```bash
U=$(scripts/demo-public.sh url)
curl -sS "$U/health"                                          # {"status":"ok",...}
curl -s -o /dev/null -w '%{http_code}\n' "$U/docs"            # 404
curl -s -o /dev/null -w '%{http_code}\n' "$U/api/v1/branches" # 401
```
**Внешняя проверка обязательна:** откройте `<URL>/health` в браузере телефона **через мобильную сеть (Wi-Fi выключен)**.

## 4. Metro для Expo Go

```bash
cd mobile && npx expo start --tunnel --clear
```
* `--clear` нужен после смены URL: `EXPO_PUBLIC_*` встраивается в бандл при сборке.
* Без явного URL приложение выводит адрес BFF из хоста Metro только для частных LAN IP; хост `*.exp.direct` BFF не обслуживает и не используется.
* `--tunnel` требует `@expo/ngrok`: Expo CLI предложит установить его при первом запуске.

## 5. Сценарии для жюри (все данные синтетические)

| Роль | Телефон | Пароль |
|---|---|---|
| Пациент | `+7 777 788 88 88` | `DEMO_PATIENT_PASSWORD` из `~/.config/mydoc-demo/public-demo.env` |
| Врач | `+7 701 555 12 34` | `DEMO_DOCTOR_PASSWORD` оттуда же |

«Быстрый вход (Demo без регистрации)» работает без пароля: публичный режим всегда синтетический. Вход по паролю тоже доступен (`DEMO_QUICK_LOGIN=false scripts/demo-public.sh start` — только по паролю). Пароли передавайте только закрытым каналом.

Пациент: главная → «Записаться» → услуга → врач (DEMO) → дата/время → подтвердить (безопасно: запись создаётся только в синтетике) → смена филиала MD ↔ MD-2 → Медкарта / Анализы (DEMO).
Врач: расписание (MD/MD-2) → пациент (DEMO) → редактор локального протокола → черновик → список протоколов. AI работает, только если на ноутбуке запущен Ollama и `AI_ENABLED=true`; иначе — ручной режим.

## 6. Инструкция для iOS-тестировщика

1. Установите **Expo Go** из App Store. Wi-Fi можно выключить: работа идёт через интернет.
2. Получите от ведущего: **QR Metro** (из терминала `npx expo start --tunnel`), **HTTPS URL BFF** (`scripts/demo-public.sh url`) и пароли.
3. До запуска приложения откройте в Safari `<URL BFF>/health` — должно быть `{"status":"ok",…}`. Если нет — сообщите ведущему; приложение не открывайте.
4. Отсканируйте QR камерой → «Открыть в Expo Go».
5. Пройдите сценарии раздела 5. Скриншоты (кнопки «Боковая» + «Громкость вверх»): выбор роли, вход, главная пациента, услуги, врачи, слоты, подтверждение, успех, смена филиала, анализы, расписание врача, карточка пациента (DEMO), редактор протокола.
6. Проверка сети: на главной включите авиарежим на 10 секунд, выключите, потяните для обновления — пользователь должен остаться в аккаунте.
7. Об ошибках сообщайте так: экран, шаги, ожидаемое/фактическое, время (для поиска в `.demo-run/bff.log`), скриншот. На скриншотах не должно быть реальных ФИО/ИИН/телефонов; в синтетическом режиме их нет.

## 7. Остановка после демонстрации

```bash
scripts/demo-public.sh stop      # только свои процессы (сверяет pid+cmdline), удаляет mobile/.env.local
# Metro: Ctrl+C
rm ~/.config/mydoc-demo/public-demo.env    # пароли жюри больше не нужны (или: init заново)
```
После `stop` публичный URL перестаёт работать навсегда.

## 8. Потеря соединения

| Симптом | Причина | Действие |
|---|---|---|
| QR не грузится | Metro tunnel | перезапустить `npx expo start --tunnel` |
| «Нет связи с сервером MyDoc BFF» | BFF/cloudflared | `scripts/demo-public.sh status`; при `stopped` — `stop` + `start` |
| После перезапуска туннеля всё «нет связи» | **URL сменился**, в бандле старый | `scripts/demo-public.sh url` → Metro с `--clear` → перезагрузить приложение |
| Главная пустая («Нет предстоящих записей», «Выбрать клинику») | BFF был недоступен при загрузке (известное ограничение UI: пустое состояние вместо ошибки) | проверить `status`, потянуть для обновления |
| 429 при входе | 5 неверных паролей | подождать 5 минут |

Сохранённая сессия **не удаляется** при временной недоступности BFF (сеть, таймаут, 5xx/502/530 от туннеля); удаляется только при 401/403. Проверено в Waydroid: BFF остановлен → приложение перезапущено → пользователь остался в аккаунте.
