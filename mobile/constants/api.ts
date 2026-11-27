import { Platform } from 'react-native';

// Configurable via EXPO_PUBLIC_API_URL (in .env or eas.json build profile).
// Defaults to local LAN backend for physical Android testing; use https://... for production.
const defaultHost =
  Platform.OS === 'android' ? 'http://10.130.26.176:8000' : 'http://localhost:8000';

export const API_BASE_URL = (process.env.EXPO_PUBLIC_API_URL || defaultHost).replace(/\/+$/, '');