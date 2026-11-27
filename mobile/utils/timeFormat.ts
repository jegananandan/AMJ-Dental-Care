/**
 * Convert 24-hour time ("16:00" or "16:00:00") to 12-hour AM/PM format ("4:00 PM").
 */
export function formatTime12h(timeStr?: string | null): string {
  if (!timeStr) return '';
  const parts = timeStr.trim().split(':');
  if (parts.length < 2) return timeStr;
  const hour24 = parseInt(parts[0], 10);
  const minute = parts[1].slice(0, 2);
  if (Number.isNaN(hour24)) return timeStr;

  const period = hour24 >= 12 ? 'PM' : 'AM';
  const hour12 = hour24 % 12 === 0 ? 12 : hour24 % 12;
  return `${hour12}:${minute} ${period}`;
}
