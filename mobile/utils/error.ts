import { API_BASE_URL } from '../constants/api';

export function getApiErrorMessage(err: any, fallback = 'Request failed.'): string {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d: any) => d?.msg || String(d)).join(', ');
  }
  if (err?.response?.status) {
    return `Server error (HTTP ${err.response.status}).`;
  }
  if (err?.code === 'ECONNABORTED') {
    return `Request timed out connecting to ${API_BASE_URL}.`;
  }
  if (err?.message) {
    return `Network error (${err.message}) connecting to ${API_BASE_URL}.`;
  }
  return fallback;
}
