
import { Platform } from 'react-native';

// Cloud backend URL
const defaultHost = 'https://amj-dental-care.onrender.com';

export const API_BASE_URL = (process.env.EXPO_PUBLIC_API_URL || defaultHost).replace(/\/+$/, '');
