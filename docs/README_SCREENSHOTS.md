# MyDoc — Connected Care: Screenshot Registry & Capture Guide

**Last updated:** 2026-12-12  
**Screenshot policy:** Only genuine screenshots captured from the running React Native / Expo application on real devices or official emulators/simulators are permitted. No generated images, Figma mockups, HTML renders, or cross-platform mislabeling.

---

## 1. Current Capture Status

| Platform | Environment Status | Captured Screens | Remaining Screens |
|---|---|---|---|
| **Android** | Pending — no Android Emulator/AVD or physical USB device attached in current Linux build environment (`adb devices` empty) | `0 / 15` | `15` (5 priority) |
| **iOS** | Pending — Linux host cannot run Xcode / iOS Simulator; requires physical iPhone running **Expo Go** (`npx expo start --tunnel`) | `0 / 15` | `15` (5 priority) |

> **Honesty note:** No placeholder or synthetic PNG files have been fabricated. All target paths below remain ready for genuine captures.

---

## 2. Target Screenshot Checklist (15 Screens)

### Priority Screens for `README.md` App Preview
| # | Role | Screen | Expo Router Route | Android Path | iOS Path | Status |
|---|---|---|---|---|---|---|
| 1 | Patient | **Patient Home** | `mobile/app/(patient)/(tabs)/home.tsx` | `assets/screenshots/android/patient-home.png` | `assets/screenshots/ios/patient-home.png` | Pending |
| 2 | Patient | **Booking Flow (Slots)** | `mobile/app/(patient)/booking-slots.tsx` | `assets/screenshots/android/booking-flow.png` | `assets/screenshots/ios/booking-flow.png` | Pending |
| 3 | Doctor | **Doctor Schedule** | `mobile/app/(doctor)/(tabs)/schedule.tsx` | `assets/screenshots/android/doctor-schedule.png` | `assets/screenshots/ios/doctor-schedule.png` | Pending |
| 4 | Patient/Doctor | **Smart Visit** | `mobile/app/(patient)/smart-visit-form.tsx` | `assets/screenshots/android/smart-visit.png` | `assets/screenshots/ios/smart-visit.png` | Pending |
| 5 | Doctor | **Protocol Editor** | `mobile/app/(doctor)/protocol-editor.tsx` | `assets/screenshots/android/protocol-editor.png` | `assets/screenshots/ios/protocol-editor.png` | Pending |

### Complete Screen Gallery Checklist
| # | Role | Screen | Expo Router Route | Target Filename (`android/` & `ios/`) | Status |
|---|---|---|---|---|---|
| 1 | Patient | Patient Home | `mobile/app/(patient)/(tabs)/home.tsx` | `patient-home.png` | Pending |
| 2 | Patient | Branch Selection | `mobile/src/components/domain/BranchSelector.tsx` (modal) | `branch-selection.png` | Pending |
| 3 | Patient | Service Selection | `mobile/app/(patient)/(tabs)/booking.tsx` | `service-selection.png` | Pending |
| 4 | Patient | Doctor Selection | `mobile/app/(patient)/booking-doctors.tsx` | `doctor-selection.png` | Pending |
| 5 | Patient | Available Time Slots | `mobile/app/(patient)/booking-slots.tsx` | `booking-flow.png` | Pending |
| 6 | Patient | Booking Confirmation | `mobile/app/(patient)/booking-confirm.tsx` | `booking-confirmation.png` | Pending |
| 7 | Patient | Patient History | `mobile/app/(patient)/(tabs)/history.tsx` | `patient-history.png` | Pending |
| 8 | Patient | Smart Visit Questionnaire | `mobile/app/(patient)/smart-visit-form.tsx` | `smart-visit.png` | Pending |
| 9 | Patient | Smart Visit Summary | `mobile/app/(patient)/smart-visit-result.tsx` | `smart-visit-summary.png` | Pending |
| 10 | Doctor | Doctor Dashboard / Schedule | `mobile/app/(doctor)/(tabs)/schedule.tsx` | `doctor-schedule.png` | Pending |
| 11 | Doctor | Patient Directory | `mobile/app/(doctor)/(tabs)/patients.tsx` | `doctor-patients.png` | Pending |
| 12 | Doctor | Patient Card | `mobile/app/(doctor)/patient-card.tsx` | `patient-card.png` | Pending |
| 13 | Doctor | Smart Visit Brief | `mobile/app/(doctor)/smart-visit-brief.tsx` | `smart-visit-brief.png` | Pending |
| 14 | Doctor | Medical Protocol Editor | `mobile/app/(doctor)/protocol-editor.tsx` | `protocol-editor.png` | Pending |
| 15 | Doctor | Protocol Preview | `mobile/app/(doctor)/protocol-preview.tsx` | `protocol-preview.png` | Pending |

---

## 3. Privacy & Visual Quality Checklist (Before Every Capture)

Before capturing any screenshot:
- [ ] Use **synthetic demo data only** (no real patient names, no real 12-digit IINs, no real phone numbers, no real medical records).
- [ ] Verify no tokens, passwords, or debug banners appear on screen.
- [ ] Clear system notifications and ensure clean status bar.
- [ ] Capture in portrait orientation at native device PNG resolution without cropping UI elements.

---

## 4. Manual Capture Instructions

### Prerequisites
1. Start the FastAPI backend with a valid `MYDOC_API_TOKEN` in `backend/.env`:
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. Set `EXPO_PUBLIC_API_BASE_URL=http://<YOUR_LAN_IP>:8000` in `mobile/.env`.
3. Start Expo with tunnel mode:
   ```bash
   cd mobile
   npx expo start --tunnel
   ```

### Capturing on Android (Physical Device or Emulator)
Connect an Android device (USB debugging enabled) or start an Android Emulator, open the app in Expo Go, navigate to each screen, and run:
```bash
chmod +x scripts/capture-android-screenshots.sh
./scripts/capture-android-screenshots.sh patient-home
./scripts/capture-android-screenshots.sh booking-flow
./scripts/capture-android-screenshots.sh doctor-schedule
./scripts/capture-android-screenshots.sh smart-visit
./scripts/capture-android-screenshots.sh protocol-editor
```

### Capturing on iOS (Physical iPhone via Expo Go)
1. Open **Expo Go** on iPhone and scan the QR code from `npx expo start --tunnel`.
2. Navigate through each screen using synthetic demo data.
3. Take native iOS screenshots (`Side Button + Volume Up`).
4. Transfer PNG files to `assets/screenshots/ios/` using the exact filenames listed in Section 2.

---

## 5. Ready-to-Enable `README.md` Gallery Snippet

Once the 5 priority PNGs exist in `assets/screenshots/android/` and `assets/screenshots/ios/`, paste this block into the **App Preview** section of `README.md`:

```html
<div align="center">
  <img src="assets/screenshots/android/patient-home.png" width="210" alt="MyDoc Android Patient Home" />
  <img src="assets/screenshots/android/booking-flow.png" width="210" alt="MyDoc Android Booking Flow" />
  <img src="assets/screenshots/android/doctor-schedule.png" width="210" alt="MyDoc Android Doctor Schedule" />
  <img src="assets/screenshots/android/smart-visit.png" width="210" alt="MyDoc Android Smart Visit" />
  <img src="assets/screenshots/android/protocol-editor.png" width="210" alt="MyDoc Android Protocol Editor" />
</div>
```
