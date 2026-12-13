> **Историческая редакция.** Актуальные статусы и расхождения между отчётами — `KNOWN_LIMITATIONS.md` (раздел «Дополнения аудита») и `QA_REPORT.md`.

# MyDoc — Connected Care: Screenshot Registry & Capture Guide

**Last updated:** 2026-12-12  
**Screenshot policy:** Only genuine screenshots captured from the running React Native / Expo application on real devices or official emulators/simulators are permitted. No generated images, Figma mockups, HTML renders, or cross-platform mislabeling.

---

## 1. Current Capture Status

| Platform | Capture Method | Captured Screens | Remaining Screens |
|---|---|---|---|
| **Android** | Live Expo Go (SDK 58) on Android Waydroid (`Pixel_7_Pro`, `540×1170`) via `adb shell screencap` | **13 / 15** (all 5 priority captured) | `2` (`doctor-patients`, `patient-card` omitted to avoid exposing real test-clinic patient names) |
| **iOS** | Pending — requires physical iPhone running **Expo Go** (`npx expo start --tunnel`) | `0 / 15` | `15` (5 priority) |

---

## 2. Complete Screenshot Registry

### Priority Screens (Featured in `README.md`)
| # | Role | Screen | Android (`assets/screenshots/android/`) | iOS (`assets/screenshots/ios/`) |
|---|---|---|---|---|
| 1 | Patient | **Patient Home** | Captured (`patient-home.png`) | Pending |
| 2 | Patient | **Booking Flow (Slots)** | Captured (`booking-flow.png`) | Pending |
| 3 | Doctor | **Doctor Schedule** | Captured (`doctor-schedule.png`) | Pending |
| 4 | Patient | **Smart Visit Questionnaire** | Captured (`smart-visit.png`) | Pending |
| 5 | Doctor | **Protocol Editor** | Captured (`protocol-editor.png`) | Pending |

### Full Gallery Checklist
| # | Role | Screen | Expo Router Route | Android Status | iOS Status |
|---|---|---|---|---|---|
| 1 | Patient | Patient Home | `mobile/app/(patient)/(tabs)/home.tsx` | Captured (`patient-home.png`) | Pending |
| 2 | Patient | Branch Selection | `mobile/src/components/domain/BranchSelector.tsx` | Captured (`branch-selection.png`) | Pending |
| 3 | Patient | Service Selection | `mobile/app/(patient)/(tabs)/booking.tsx` | Captured (`service-selection.png`) | Pending |
| 4 | Patient | Doctor Selection | `mobile/app/(patient)/booking-doctors.tsx` | Captured (`doctor-selection.png`) | Pending |
| 5 | Patient | Available Time Slots | `mobile/app/(patient)/booking-slots.tsx` | Captured (`booking-flow.png`) | Pending |
| 6 | Patient | Booking Confirmation | `mobile/app/(patient)/booking-confirm.tsx` | Captured (`booking-confirmation.png`) | Pending |
| 7 | Patient | Patient History | `mobile/app/(patient)/(tabs)/history.tsx` | Captured (`patient-history.png`) | Pending |
| 8 | Patient | Smart Visit Questionnaire | `mobile/app/(patient)/smart-visit-form.tsx` | Captured (`smart-visit.png`) | Pending |
| 9 | Patient | Smart Visit Summary | `mobile/app/(patient)/smart-visit-result.tsx` | Captured (`smart-visit-summary.png`) | Pending |
| 10 | Doctor | Doctor Schedule & Dashboard | `mobile/app/(doctor)/(tabs)/schedule.tsx` | Captured (`doctor-schedule.png`) | Pending |
| 11 | Doctor | Patient Directory | `mobile/app/(doctor)/(tabs)/patients.tsx` | Skipped (privacy: live test clinic contains real names) | Pending |
| 12 | Doctor | Patient Card | `mobile/app/(doctor)/patient-card.tsx` | Skipped (privacy: live test clinic contains real names) | Pending |
| 13 | Doctor | Smart Visit Brief | `mobile/app/(doctor)/smart-visit-brief.tsx` | Captured (`smart-visit-brief.png`) | Pending |
| 14 | Doctor | Local Protocol Editor | `mobile/app/(doctor)/protocol-editor.tsx` | Captured (`protocol-editor.png`) | Pending |
| 15 | Doctor | Protocol Preview | `mobile/app/(doctor)/protocol-preview.tsx` | Captured (`protocol-preview.png`) | Pending |

---

## 3. Privacy Verification (Completed for Android Captures)

- [x] Zero real patient IINs, phones, or medical records visible.
- [x] Synthetic demo names (`Айгерим Нурланова (Demo)`, `Врач-терапевт (Demo)`) used for Smart Visit and Protocol screens.
- [x] Doctor Schedule shows only numeric `Пациент ID` without personal details.
- [x] Zero API tokens, passwords, or secrets visible.

---

## 4. Capturing Remaining iOS Screenshots (Physical iPhone via Expo Go)

1. Start the FastAPI backend and Expo tunnel:
   ```bash
   cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   cd mobile && npx expo start --tunnel
   ```
2. Open **Expo Go** on iPhone, scan the QR code, and capture native PNG screenshots (`Side Button + Volume Up`).
3. Copy PNGs into `assets/screenshots/ios/` using matching filenames (`patient-home.png`, `booking-flow.png`, `doctor-schedule.png`, `smart-visit.png`, `protocol-editor.png`).
4. Add an iOS `<div align="center">` gallery block in `README.md` under **Android & iOS**.
