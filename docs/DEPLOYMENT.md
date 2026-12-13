# DEPLOYMENT.md

## Backend (local / demo)
```bash
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # заполнить MYDOC_API_TOKEN (только здесь!), пароли demo, DEMO_PATIENT_ID (синтетический)
APP_ENV=demo .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Production: `APP_ENV=production`, `SESSION_SECRET` ≥32 случайных символов, явные `CORS_ALLOW_ORIGINS`; demo-вход недоступен (рабочего auth-провайдера в MyDoc v1.1 нет).

## Mobile
```bash
cd mobile && npm ci && EXPO_PUBLIC_API_BASE_URL=http://<LAN-IP>:8000 npx expo start
```
Секреты MyDoc в `EXPO_PUBLIC_*` не класть.

## Waydroid (проверено 2026-12-13)
Хостовый firewall может блокировать порты кроме 8081 из `waydroid0`. Рабочая схема без правки firewall:
```bash
adb connect <waydroid-ip>:5555
adb reverse tcp:8082 tcp:8082
# backend на 127.0.0.1:8082
EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8082 EXPO_PUBLIC_FORCE_API_BASE_URL=1 \
REACT_NATIVE_PACKAGER_HOSTNAME=192.168.240.1 npx expo start --port 8081
adb shell am start -a android.intent.action.VIEW -d exp://192.168.240.1:8081 host.exp.exponent
```
Скриншоты: `adb exec-out screencap -p` (отрезать строку-предупреждение перед PNG-заголовком).

## Развёртывание
Один процесс (rate limiter и login throttle внутрипроцессные). Публикация в сеть не выполнялась.
