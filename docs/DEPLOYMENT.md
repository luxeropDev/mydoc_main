# DEPLOYMENT.md

## Backend (local / demo)
```bash
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env    # MYDOC_API_TOKEN (только здесь!), demo-пароли, DEMO_PATIENT_ID, SESSION_SECRET
APP_ENV=demo .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- `DEMO_PATIENT_ID` — карта официального тестового пациента организатора. При входе BFF проверяет, что телефон карты совпадает с `DEMO_PATIENT_PHONE`; иначе сессия не привязывается.
- `SESSION_SECRET` (≥32 случайных символов) — чтобы сессии переживали перезапуск BFF: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.
- Локальная БД `backend/data/mydoc_local.db` создаётся/мигрирует автоматически (перед миграцией — копия `*.pre-v2-*.bak`). Каталог исключён из Git.
- Production: `APP_ENV=production`, явные `CORS_ALLOW_ORIGINS`; demo-вход выключен (официального auth API MyDoc нет).

## AI Protocol Assistant (опционально)
```bash
ollama serve                      # локально, без ключей
ollama pull qwen3.5:4b            # ~3.3 ГБ, нужно ≥ 8 ГБ ОЗУ вместе с эмулятором
# backend/.env
AI_ENABLED=true
AI_PROVIDER=ollama
AI_MODEL=qwen3.5:4b
AI_TIMEOUT_SECONDS=120
```
Облачные провайдеры: `AI_PROVIDER=gemini|openai`, `AI_API_KEY=…`, `AI_MODEL=…` (ключ только в backend `.env`). Без настройки AI приложение работает, кнопка AI неактивна с пояснением.

## Mobile
```bash
cd mobile && npm ci            # mobile/.npmrc: legacy-peer-deps=true (см. README)
EXPO_PUBLIC_API_BASE_URL=http://<LAN-IP>:8000 npx expo start     # телефон в той же сети
```
Секреты (`MYDOC_API_TOKEN`, `AI_API_KEY`) в `EXPO_PUBLIC_*` не класть. iPhone — `IOS_TESTING_GUIDE.md`.

## Waydroid (проверено 2026-12-13)
Без открытия портов наружу и без правки firewall — через `adb reverse`:
```bash
adb connect <waydroid-ip>:5555
adb reverse tcp:8081 tcp:8081      # Metro
adb reverse tcp:8010 tcp:8010      # BFF
cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8010
cd mobile && EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8010 EXPO_PUBLIC_FORCE_API_BASE_URL=1 \
  npx expo start --localhost --port 8081
adb shell am start -a android.intent.action.VIEW -d exp://127.0.0.1:8081 host.exp.exponent
```
- Не запускайте Metro с `CI=1`: в этом режиме отключено отслеживание файлов и правки не попадают в бандл.
- Скриншоты: `adb shell screencap -p /sdcard/s.png && adb pull /sdcard/s.png` (`exec-out` добавляет строку-предупреждение драйвера перед PNG).
- Кириллицу через `adb shell input text` ввести нельзя; для демонстрации AI редактор принимает параметр deep link `prefillNotes` (`exp://127.0.0.1:8081/--/protocol-editor?prefillNotes=…`).
- Уберите правила после проверки: `adb reverse --remove-all`.

## Развёртывание
Один процесс uvicorn (rate limiter MyDoc, login throttle, AI-лимит, Idempotency-Key — внутрипроцессные). Публикация BFF для жюри — только в синтетическом режиме (HTTPS-туннель, `PUBLIC_DEMO=true`, `MYDOC_MODE=synthetic`, `scripts/demo-public.sh`), см. `DEMO_DEPLOYMENT_GUIDE.md`. Режим `live` (реальный MyDoc API) в интернет не публикуется.
