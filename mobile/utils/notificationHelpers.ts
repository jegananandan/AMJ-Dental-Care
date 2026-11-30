export interface NotificationLike {
  is_read: boolean;
  related_appointment_id?: string | null;
}

/**
 * Count unread notifications accurately from a notification list.
 */
export function countUnreadNotifications(items: NotificationLike[] | null | undefined): number {
  if (!Array.isArray(items)) return 0;
  return items.reduce((count, item) => (item && !item.is_read ? count + 1 : count), 0);
}

/**
 * Resolve the navigation target for a tapped notification, or null if none applies.
 */
export function getNotificationTargetRoute(item: NotificationLike | null | undefined): string | null {
  const apptId = item?.related_appointment_id?.trim();
  if (!apptId) return null;
  return `/appointments/${apptId}`;
}

/**
 * Format an ISO timestamp for readable notification display.
 */
export function formatNotificationTimestamp(iso?: string | null): string {
  if (!iso) return '';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return '';
  return dt.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  });
}
