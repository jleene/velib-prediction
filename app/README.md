# Vélib forecast: mobile app

Expo / React Native app (iOS, Android, web) on top of the forecast API in `src/api.py`.

Status: prototype. Type-checked and run in a browser (Expo web); not yet tried on a phone.
The API runs locally, so the phone has to be on the same network as the computer.

- **Stations**: live bikes and free docks for every station, sorted by distance when
  location is allowed, with search and a map view (phone only).
- **Station**: current state and forecast from +15 min to +24 h.

## Run it

1. Start the API from the repo root (it needs `live_model.json`, see `python -m src.live_model`):

   ```bash
   uvicorn src.api:app --host 0.0.0.0 --port 8000
   ```

2. Start the app:

   ```bash
   cd app
   npm install
   npx expo start
   ```

   - **On your phone**: install *Expo Go* from the App Store / Play Store, be on the
     same Wi-Fi as the computer, and scan the QR code. Point the app at the computer's
     IP so the phone can reach the API:

     ```bash
     EXPO_PUBLIC_API_URL=http://<your-computer-ip>:8000 npx expo start
     ```

     (`ipconfig getifaddr en0` gives the IP on a Mac.)
   - **In a browser**: press `w`. The map is phone-only.

## Structure

| Path | Role |
|---|---|
| `App.tsx` | navigation (stations list → station page) |
| `src/api.ts` | API client and types |
| `src/screens/StationsScreen.tsx` | list, search, distance sort, map toggle |
| `src/screens/StationScreen.tsx` | current state and forecast bars |
| `src/components/StationMap.tsx` | map (`react-native-maps`), with a web fallback in `.web.tsx` |
| `src/theme.ts` | colours, distance and time formatting |
