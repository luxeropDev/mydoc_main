<div align="center">

# MyDoc — Connected Care

**One connected healthcare experience for patients and doctors.**

MyDoc — Connected Care is a cross-platform mobile application that connects patients, doctors and medical organizations through the existing MyDoc healthcare information system.

<p>
  <img src="https://img.shields.io/badge/Platform-Android%20%7C%20iOS-176B55?style=flat-square" alt="Android and iOS" />
  <img src="https://img.shields.io/badge/Expo-React%20Native-104C3E?style=flat-square&logo=expo&logoColor=white" alt="Expo React Native" />
  <img src="https://img.shields.io/badge/TypeScript-Strict-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-BFF%20Gateway-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/API-MyDoc%20REST%20v1.1-176B55?style=flat-square" alt="MyDoc REST API v1.1" />
</p>

<p>
  <a href="#app-preview">App Preview</a> ·
  <a href="#key-features">Key Features</a> ·
  <a href="#killer-feature--smart-visit">Smart Visit</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="docs/API_CONTRACT.md">API Contract</a> ·
  <a href="docs/KNOWN_LIMITATIONS.md">Limitations</a>
</p>

</div>

---

## App Preview

MyDoc — Connected Care runs from a single React Native / Expo codebase on both **Android** and **iOS** (via Expo Go).

> **Screenshot Capture Status (Updated 2026-12-12):**  
> Real device screenshots for **Android** and **iOS** are pending manual capture on physical smartphones / official emulators (no Android emulator or macOS iOS Simulator was attached in the headless Linux build environment). In accordance with strict authenticity rules, **no synthetic, AI-generated, or HTML-mockup screenshots are included**.  
> See [docs/README_SCREENSHOTS.md](docs/README_SCREENSHOTS.md) for the complete 15-screen capture checklist, privacy verification rules, and 1-command capture tooling (`scripts/capture-android-screenshots.sh`).

### Patient Experience (Implemented Screens)

| Screen | Expo Router Route | Target Screenshot Path |
|---|---|---|
| **Patient Home** | [`mobile/app/(patient)/(tabs)/home.tsx`](<mobile/app/(patient)/(tabs)/home.tsx>) | `assets/screenshots/android/patient-home.png` · `assets/screenshots/ios/patient-home.png` |
| **Branch & Service Selection** | [`mobile/app/(patient)/(tabs)/booking.tsx`](<mobile/app/(patient)/(tabs)/booking.tsx>) | `assets/screenshots/android/service-selection.png` · `assets/screenshots/ios/service-selection.png` |
| **Doctor Selection** | [`mobile/app/(patient)/booking-doctors.tsx`](<mobile/app/(patient)/booking-doctors.tsx>) | `assets/screenshots/android/doctor-selection.png` · `assets/screenshots/ios/doctor-selection.png` |
| **Available Time Slots** | [`mobile/app/(patient)/booking-slots.tsx`](<mobile/app/(patient)/booking-slots.tsx>) | `assets/screenshots/android/booking-flow.png` · `assets/screenshots/ios/booking-flow.png` |
| **Booking Confirmation** | [`mobile/app/(patient)/booking-confirm.tsx`](<mobile/app/(patient)/booking-confirm.tsx>) | `assets/screenshots/android/booking-confirmation.png` · `assets/screenshots/ios/booking-confirmation.png` |
| **Medical History & Exams** | [`mobile/app/(patient)/(tabs)/history.tsx`](<mobile/app/(patient)/(tabs)/history.tsx>) | `assets/screenshots/android/patient-history.png` · `assets/screenshots/ios/patient-history.png` |
| **Smart Visit Questionnaire** | [`mobile/app/(patient)/smart-visit-form.tsx`](<mobile/app/(patient)/smart-visit-form.tsx>) | `assets/screenshots/android/smart-visit.png` · `assets/screenshots/ios/smart-visit.png` |

### Doctor Experience (Implemented Screens)

| Screen | Expo Router Route | Target Screenshot Path |
|---|---|---|
| **Doctor Schedule & Dashboard** | [`mobile/app/(doctor)/(tabs)/schedule.tsx`](<mobile/app/(doctor)/(tabs)/schedule.tsx>) | `assets/screenshots/android/doctor-schedule.png` · `assets/screenshots/ios/doctor-schedule.png` |
| **Patient Directory** | [`mobile/app/(doctor)/(tabs)/patients.tsx`](<mobile/app/(doctor)/(tabs)/patients.tsx>) | `assets/screenshots/android/doctor-patients.png` · `assets/screenshots/ios/doctor-patients.png` |
| **Patient Card & History** | [`mobile/app/(doctor)/patient-card.tsx`](<mobile/app/(doctor)/patient-card.tsx>) | `assets/screenshots/android/patient-card.png` · `assets/screenshots/ios/patient-card.png` |
| **Smart Visit Brief** | [`mobile/app/(doctor)/smart-visit-brief.tsx`](<mobile/app/(doctor)/smart-visit-brief.tsx>) | `assets/screenshots/android/smart-visit-brief.png` · `assets/screenshots/ios/smart-visit-brief.png` |
| **Local Protocol Editor** | [`mobile/app/(doctor)/protocol-editor.tsx`](<mobile/app/(doctor)/protocol-editor.tsx>) | `assets/screenshots/android/protocol-editor.png` · `assets/screenshots/ios/protocol-editor.png` |
| **Protocol Preview** | [`mobile/app/(doctor)/protocol-preview.tsx`](<mobile/app/(doctor)/protocol-preview.tsx>) | `assets/screenshots/android/protocol-preview.png` · `assets/screenshots/ios/protocol-preview.png` |

### Android & iOS

- **Android**: Native React Native runtime via Expo Go or EAS build. Capture helper: [`scripts/capture-android-screenshots.sh`](scripts/capture-android-screenshots.sh).
- **iOS**: Native React Native runtime on physical iPhone via **Expo Go** (`npx expo start --tunnel`). Both platforms share one codebase while respecting platform-specific safe areas, status bar, and keyboard behavior.

---

## About the Project

Built for **MedTech Hackathon 2026** (MyDoc Case, Astana Hub / SKO Hub), **MyDoc — Connected Care** extends the existing MyDoc medical information system (MIS) to mobile without duplicating the clinic's core EHR database. Instead of shipping a separate app for every clinic or branch, organizations onboard dynamically through MyDoc branch data (`GET /branches`).

---

## The Problem

- Clinics using MyDoc operate primarily on desktop workstations; patients and doctors lack a unified mobile interface.
- Multi-branch clinics have distinct services, doctors, schedules, and prices — building separate mobile apps per clinic does not scale.
- Patients often forget key symptoms, medications, or questions until after the consultation, while doctors spend valuable appointment minutes gathering basic intake context.

---

## Our Solution

**MyDoc — Connected Care** unifies clinic preparation, live booking, and consultation workflow in one calm, clinical-grade mobile app:

1. **Multi-branch by design** — Switching between branches (e.g., `MD` and `MD-2`) resets incompatible selections and isolates every API query by `branch_id`.
2. **Real MyDoc REST API v1.1 integration** — Live services, doctors, free slots, appointment creation/cancellation, visit journal, patients, and `status=1` exams come directly from MyDoc via a secure FastAPI BFF gateway.
3. **Smart Visit pre-consultation flow** — Connects patient preparation directly to the doctor's review screen and local protocol editor.

---

## Key Features

### Patient Experience
- **Multi-branch selection** — Switch between real MyDoc branches without cross-branch data contamination.
- **Doctor and service discovery** — Browse real online-bookable categories, services, price ranges, durations, and available specialists.
- **Real-time available slots from MyDoc** — Pick only genuine free dates (`available_dates`) and slots returned by `/bookingavailability`.
- **Appointment creation & cancellation** — Book for an existing patient (`cl_id`) or new patient with strict validation (`dd.mm.YYYY`, phone digits, 12-digit IIN/passport), and cancel visits via `DELETE /appointments/{id}`.
- **Appointment & medical visit history** — View upcoming/past appointments from `/journal` (with statuses 1–5) and completed exams from `/patient-seeing?status=1`.
- **Smart Visit preparation** — Capture complaints, medications, and questions calmly before the appointment.

### Doctor Experience
- **Doctor schedule** — Inspect real clinic appointments from `/journal` alongside shift schedules from `/worktime`, filtered by branch, date, and doctor.
- **Patient information & history** — Search branch patients (`/patients`), view masked IINs, visit history, and available `status=1` exams.
- **Smart Visit Brief** — Review both the patient's verbatim original answers and a structured brief, edit entries, and confirm before consultation.
- **Local protocol editor & preview** — Draft, edit, and preview structured clinical protocols with explicit non-synced demo labeling.

### Platform
- **Android and iOS** from one React Native + Expo TypeScript codebase.
- **FastAPI Backend-for-Frontend** protecting the MyDoc subscriber token, enforcing configurable rate limits, and redacting PII from logs.
- **Branch-aware caching & state** using TanStack Query + Zustand.

---

## Patient Experience

The patient workspace uses a 4-tab navigation structure (**Home · Booking · History · Profile**) and a guided 9-step booking wizard:

1. Select branch (`GET /branches`) -> 2. Filter category -> 3. Pick service (`GET /bookingservices`) -> 4. Pick doctor (`GET /bookingstaff`) -> 5. Pick real date -> 6. Pick free time slot (`GET /bookingavailability`) -> 7. Select existing patient or enter validated patient info with real `/countries` & `/patientsources` -> 8. Confirm (`POST /appointments`) -> 9. View real MyDoc booking confirmation ID and launch **Smart Visit**.

---

## Doctor Experience

The doctor workspace uses a 5-tab navigation structure (**Schedule · Patients · Smart Visit · Protocols · Profile**):

- Real-time branch schedule aggregated from `/journal`, `/worktime`, `/users`, `/positions`, and `/userpositions`.
- Patient card uniting demographics (with masked IIN), visit history, `status=1` exams, linked Smart Visit briefs, and 1-tap launch into the local protocol editor.
- Local protocol editor supporting multiple templates (*Консультативный приём*, *Первичный осмотр терапевта*, *УЗИ-диагностика*, *Справка / заключение*), draft saving, completion status, and clean document preview — always displaying: **"Локальный демонстрационный протокол — не отправлен в MyDoc"**.

---

## Killer Feature — Smart Visit

Smart Visit bridges the gap between booking an appointment and walking into the consultation room:

1. **Patient prepares for an appointment** — Answers up to 7 optional, non-diagnostic questions in plain language (reason, complaints, duration, triggers/relief, medications, notes, questions).
2. **Patient submits context** — Original answers are preserved verbatim without dropping details.
3. **Smart Visit structures the submitted information** — Produces a clear 7-section brief including an *"Items to clarify"* checklist for omitted fields.
4. **Doctor reviews both views** — Toggles between the **Structured Brief** and **Original Patient Answers** to verify accuracy.
5. **Doctor edits and transitions to protocol** — Confirms edits and pre-fills Complaints & Anamnesis in the local protocol editor with one tap.

### Clinical Safety Boundaries
- Smart Visit **does not diagnose** conditions.
- Smart Visit **does not prescribe** treatments or recommend dosages.
- The **doctor remains solely responsible** for clinical interpretation and every protocol entry.
- The current implementation uses **deterministic local structuring** (not an external AI model).
- **Patient medical data is never sent to external LLM services.**

---

## MyDoc API Integration

All MyDoc API requests flow exclusively through the FastAPI BFF to `https://api.my-doc.kz/api/`:

- **Authorization**: `Authorization: <MYDOC_API_TOKEN>` (without `Bearer` prefix, strictly per MyDoc API v1.1).
- **Envelope validation**: Checks `IsSuccess` on every response (even HTTP `200 OK`), mapping business errors such as busy slots (`409`), missing windows (`409`), blacklists (`403`), and missing `online_access` (`403`).
- **Timezone**: `Asia/Almaty` (`UTC+5`), formatting `last_update_time` as `YYYY-MM-DD HH:MM:SS` without `Z` or `+05:00`.
- **Rate limiting**: Centralized serialized scheduler (`MYDOC_RATE_LIMIT_INTERVAL_SEC`) configurable for both the increased hackathon test limit (`0.35s`) and production limit (`2.0s`). Safe `GET` requests use TTL caching and exponential backoff; mutating `POST`/`DELETE`/`PATCH` requests are never auto-retried.

<details>
<summary><strong>Supported MyDoc REST API v1.1 Endpoints (21 endpoints)</strong></summary>

| Domain | Endpoints |
|---|---|
| **Branches & Meta** | `GET /branches`, `GET /branches/{id}`, `GET /countries`, `GET /patientsources` |
| **Catalog & Booking** | `GET /services`, `GET /servicecategories`, `GET /bookingservices`, `GET /bookingstaff`, `GET /bookingavailability` |
| **Appointments** | `POST /appointments`, `DELETE /appointments/{id}`, `PATCH /appointments/{id}` |
| **Clinical & Journal** | `GET /journal`, `GET /patients`, `POST /patients`, `GET /patient-seeing` (`status=1` enforced) |
| **Doctor Schedule** | `GET /worktime`, `GET /users`, `GET /positions`, `GET /userpositions` |
| **Payments (Read-only)** | `GET /paymentchecks` |

</details>

Full field-level contract: [docs/API_CONTRACT.md](docs/API_CONTRACT.md).

---

## Architecture

<div align="center">
  <img src="assets/architecture/system-architecture.svg" width="860" alt="MyDoc Connected Care System Architecture" />
</div>

```mermaid
flowchart TD
    Users["Patient / Doctor"] --> Mobile["React Native + Expo\n(iOS & Android · No API Secrets)"]
    Mobile -->|"HTTPS / JSON"| BFF["FastAPI BFF Gateway\n(ENV Token · Rate Limiter · TTL Cache · PII Redaction)"]
    BFF -->|"Real Data · Authorization: TOKEN"| MyDoc["MyDoc REST API v1.1\n(Branches, Booking, Journal, Patients, Seeing)"]
    BFF -.->|"Local Demo Storage (Not Synced to MyDoc)"| Local["Local Demo Modules\n• Demo Auth\n• Smart Visit Briefs\n• Local Protocol Editor"]
```

Detailed architecture & state management notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Mobile** | React Native, Expo, TypeScript, Expo Router, TanStack Query, Zustand, React Hook Form, Zod, Lucide React Native, React Native Safe Area Context, React Native Reanimated, React Native Gesture Handler, Expo Secure Store |
| **Backend** | Python 3, FastAPI, Pydantic v2, pydantic-settings, HTTPX, Uvicorn, python-dotenv |
| **Integration** | MyDoc REST API v1.1 (`https://api.my-doc.kz/api/`) |
| **Testing & Quality** | `pytest`, `pytest-asyncio`, TypeScript strict typecheck (`tsc --noEmit`) |

---

## Project Structure

```text
mydocSystem/
├── assets/
│   ├── architecture/
│   │   └── system-architecture.svg   # System architecture diagram
│   └── screenshots/
│       ├── android/                  # Real Android screenshots (pending capture)
│       ├── ios/                      # Real iOS screenshots (pending capture)
│       └── shared/
├── backend/
│   ├── app/
│   │   ├── api/v1/                   # auth, mydoc, smart_visit, protocols
│   │   ├── core/                     # config, logging (PII redaction), exceptions
│   │   ├── integrations/             # mydoc_client, rate_limiter, cache, response_parser
│   │   ├── schemas/                  # Pydantic request/response validation
│   │   ├── services/                 # auth, smart_visit, protocol, local_store
│   │   ├── utils/                    # Asia/Almaty time helpers, IIN/phone masking
│   │   └── main.py
│   ├── tests/                        # pytest test suite (12 tests)
│   ├── requirements.txt
│   └── .env.example
├── mobile/
│   ├── app/
│   │   ├── (auth)/                   # role-select, login (Demo Mode)
│   │   ├── (patient)/                # (tabs) + booking wizard + Smart Visit
│   │   ├── (doctor)/                 # (tabs) + patient card + Smart Visit Brief + protocol editor/preview
│   │   ├── _layout.tsx
│   │   └── index.tsx
│   ├── src/
│   │   ├── components/               # UI design system + domain cards + BranchSelector
│   │   ├── services/                 # Typed BFF HTTP client
│   │   ├── store/                    # Zustand stores (session, branch, booking)
│   │   ├── theme/                    # Clinical Clarity design tokens
│   │   ├── types/                    # Shared TypeScript contracts
│   │   └── utils/                    # KZT, duration, Almaty date formatters
│   ├── app.json
│   ├── package.json
│   └── .env.example
├── docs/                             # Requirements, API contract, architecture, limitations, screenshots guide
├── scripts/
│   └── capture-android-screenshots.sh
└── README.md
```

---

## Getting Started

### Prerequisites
- **Node.js** (18+ / tested on v26.15.0) and **npm**
- **Python** (3.11+ / tested on 3.14.10)
- **Expo Go** installed on a physical iPhone and/or Android smartphone
- A valid **MyDoc subscriber API token** for live API integration scenarios

---

## Environment Configuration

Never commit `.env` files or API tokens. Copy the `.env.example` templates and fill in local values:

### Backend (`backend/.env`)
| Variable | Purpose | Example / Default |
|---|---|---|
| `MYDOC_API_BASE_URL` | MyDoc REST API v1.1 base URL | `https://api.my-doc.kz/api` |
| `MYDOC_API_TOKEN` | Subscriber token (**server-side only**) | `replace-with-your-mydoc-subscriber-token` |
| `MYDOC_RATE_LIMIT_INTERVAL_SEC` | Minimum interval between MyDoc calls | `0.35` (test) / `2.0` (prod) |
| `MYDOC_CACHE_TTL_SEC` | Reference catalog TTL cache (seconds) | `300` |
| `DEMO_AUTH_ENABLED` | Enable Demo Mode login | `true` |

### Mobile (`mobile/.env`)
| Variable | Purpose | Example |
|---|---|---|
| `EXPO_PUBLIC_API_BASE_URL` | Reachable URL of your FastAPI BFF | `http://192.168.1.50:8000` |

> **Important for physical phones:** Do **not** use `localhost` in `mobile/.env` when testing on a real Android phone or iPhone. Use your computer's LAN IP (on the same Wi-Fi) or a public tunnel URL pointing to port `8000`. Never place `MYDOC_API_TOKEN` in `mobile/.env`.

---

## Running the Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env and set MYDOC_API_TOKEN
```

Start the FastAPI server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Verify health and run backend tests:

```bash
curl http://localhost:8000/health
PYTHONPATH=. pytest -v
```

---

## Running the Mobile App

```bash
cd mobile
npm install --legacy-peer-deps
cp .env.example .env
# Edit mobile/.env and set EXPO_PUBLIC_API_BASE_URL to your reachable backend URL
```

Verify TypeScript types:

```bash
npm run typecheck
```

Start Expo with tunnel mode:

```bash
npx expo start --tunnel
```

---

## iOS / Expo Go

1. Install **Expo Go** from the App Store on a physical iPhone.
2. Ensure the FastAPI backend is running and reachable from the iPhone (`EXPO_PUBLIC_API_BASE_URL`).
3. Run `npx expo start --tunnel` inside `mobile/`.
4. Scan the QR code with the iPhone Camera app to open directly in **Expo Go**.
5. Keep both the backend server and Expo tunnel active during live evaluation.

---

## Android

1. Install **Expo Go** on an Android device (or launch an Android Emulator).
2. Run `npx expo start --tunnel` (or `npm run android` for a local emulator/USB device).
3. Scan the QR code in Expo Go. On Android Emulator, `mobile/src/services/api.ts` automatically maps localhost fallback to `http://10.0.2.2:8000`.

---

## Demo Mode & Limitations

Every feature not yet exposed by MyDoc REST API v1.1 is transparently labeled in the UI and documented in [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md):

| Feature | MyDoc API v1.1 Status | Current App Behavior |
|---|---|---|
| **Patient & Doctor Auth** | Not yet published | Local **Demo Mode** without mandatory registration barrier |
| **Clinical Protocols** | Not exposed in API v1.1 | Local editor & preview labeled *"Локальный демонстрационный протокол — не отправлен в MyDoc"* |
| **Smart Visit** | Value-add hackathon feature | Local deterministic structuring + JSON storage on BFF |
| **Exams (`/patient-seeing`)** | `status=1` required; may return `404`/empty on test subscriber | Real API call with `status=1` and graceful fallback state |
| **Payments (Kaspi / WebKassa)** | Read-only `/paymentchecks`; no mobile checkout trigger | Displays real checks (if present) + honest integration notice; no simulated charges |

---

## Security & Privacy

- **MyDoc API token is stored strictly on the backend** via environment variables and is never bundled in React Native or returned to clients.
- **Secrets are loaded through `.env`** and excluded from version control via [`.gitignore`](.gitignore).
- **Sensitive patient information is not written to logs** — structured backend logging redacts `Authorization`, `token`, `password`, `iin`, `cl_iin`, `phone`, and `cl_phone`.
- **IIN values are masked** (`900515******`) in patient lists and headers.
- **Demo data is synthetic**; demo authentication is explicitly marked and is **not** production authentication.
- **Local protocols are not synchronized with MyDoc** and are clearly badged as local demo documents.
- **No external LLM processing** of patient data occurs in Smart Visit.

---

## Team

Structured for parallel execution by a 3-person hackathon team (see [docs/TEAM_WORKFLOW.md](docs/TEAM_WORKFLOW.md)):

- **Tech Lead** — System architecture, FastAPI BFF, MyDoc API v1.1 integration, rate limiting, security, shared TypeScript contracts.
- **Teammate 2 (iOS & QA)** — Real iPhone / Expo Go validation, Android verification, safe areas, keyboard UX, smoke testing scenarios A–E.
- **Teammate 3 (UI & Product)** — Design system components, patient booking UX, Smart Visit screens, documentation, and 3-minute live demo.

---

## Roadmap

- [ ] Capture and commit real **Android** and **iOS** screenshots to `assets/screenshots/` (see [docs/README_SCREENSHOTS.md](docs/README_SCREENSHOTS.md)).
- [ ] Replace Demo Auth with official MyDoc patient/doctor authentication endpoints once published.
- [ ] Connect native protocol templates and PNG digital signature sync when MyDoc protocol write APIs become available.
- [ ] Add appointment rescheduling UI backed by the already-integrated `PATCH /api/v1/appointments/{id}` BFF endpoint.
- [ ] Integrate mobile push notifications alongside MyDoc's existing Green API WhatsApp notifications.

---

## License

Developed for **MedTech Hackathon 2026** (MyDoc Case, ТОО «La Fiesta Petro» / SKO Hub). Licensing and intellectual property transfer terms follow the official Hackathon Regulations documented in [MEDTECH_HACKATHON_MYDOC_FULL.md](MEDTECH_HACKATHON_MYDOC_FULL.md).
