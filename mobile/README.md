# AMJ Dental Care — Mobile App (Expo + React Native)

Patient mobile application built with Expo Router, TypeScript, and Zustand.

## Run Locally

```powershell
npm install
npx expo start
```

Set `EXPO_PUBLIC_API_URL` if testing on a physical device on your LAN (e.g. `http://192.168.1.10:8000`). Android emulator defaults to `http://10.0.2.2:8000`.

## Build Installable Android APK (EAS Build)

1. Install EAS CLI: `npm install -g eas-cli`
2. Log in to Expo: `eas login`
3. Build preview APK:
   ```powershell
   eas build -p android --profile preview
   ```
4. Download the `.apk` from the EAS build link and install on your Android phone.
