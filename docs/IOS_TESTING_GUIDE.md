# Инструкция по проверке и снятию скриншотов на iOS (iPhone + Expo Go)

> Статус iOS (ревизия 2026-12-13): config — VERIFIED (`expo config`: bundleIdentifier `kz.mydoc.connectedcare`, SDK 58); iOS JS-bundle export — см. `QA_REPORT.md`; iOS Simulator — NOT TESTED (Linux); физический iPhone — **не подтверждено аудитом**: `FINAL_ENGINEERING_AUDIT.md` заявляет проверку на iPhone 8 (14 скриншотов в `assets/screenshots/ios/`), другие документы говорят NOT TESTED. Скриншоты существуют, но их происхождение проверить нельзя.

## 1. Подготовка компьютера (Backend + Expo)

1. Убедитесь, что компьютер и iPhone подключены к одной Wi-Fi сети (или используйте `--tunnel`).
2. Запустите backend BFF на всех интерфейсах:
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. Узнайте локальный IP-адрес компьютера в сети Wi-Fi:
   ```bash
   ip -4 addr show | grep inet
   ```
   (Например, `192.168.1.42`).
4. Укажите адрес backend в `mobile/.env`:
   ```env
   EXPO_PUBLIC_API_BASE_URL=http://192.168.1.42:8000
   ```
   > Почему не `localhost`? На физическом iPhone адрес `localhost` (`127.0.0.1`) указывает на сам iPhone, а не на компьютер разработчика. Поэтому нужен LAN IP компьютера или публичный HTTPS-туннель (при использовании `--tunnel`).
5. Запустите Expo Metro:
   ```bash
   cd mobile
   npx expo start --tunnel
   ```

## 2. Запуск на физическом iPhone

1. Установите **Expo Go** из App Store.
2. Откройте камеру iPhone и отсканируйте QR-код из терминала (или откройте `exp://...` ссылку в Expo Go).
3. Дождитесь загрузки шрифтов (Playfair Display, Manrope) и появления экрана выбора роли.

## 3. Пять обязательных сценариев для проверки и скриншотов

Перед снятием скриншотов убедитесь, что используются только синтетические тестовые данные (никаких реальных ИИН, телефонов и персональных данных).

| # | Экран | Действие на iPhone | Имя файла PNG |
|---|---|---|---|
| 1 | Главная пациента | Войти как пациент (Demo), выбрать филиал `MD` | `assets/screenshots/ios/patient-home.png` |
| 2 | Выбор врача и слотов | Открыть «Запись» -> услуга -> врач -> выбрать дату и слот | `assets/screenshots/ios/booking-flow.png` |
| 3 | Расписание врача | Переключиться в режим врача -> открыть «Расписание» | `assets/screenshots/ios/doctor-schedule.png` |
| 4 | Анкета Smart Visit | В режиме пациента нажать «Подготовиться» -> выбрать жалобы | `assets/screenshots/ios/smart-visit.png` |
| 5 | Редактор протокола | В режиме врача открыть «Протоколы» -> «Новый протокол» | `assets/screenshots/ios/protocol-editor.png` |

## 4. Чек-лист проверки на iPhone

- [ ] Safe Area (вырез Dynamic Island / Notch и нижний Home Indicator не перекрывают элементы).
- [ ] Клавиатура не перекрывает поля ввода на экранах входа, Smart Visit и редактора протокола.
- [ ] Переключение филиалов `MD` <-> `MD - 2` обновляет услуги, врачей и расписание без смешивания данных.
- [ ] Все PNG-скриншоты сохранены в `assets/screenshots/ios/` и проверены на отсутствие ПДн.
