import test from 'node:test';
import assert from 'node:assert/strict';
import {
  countUnreadNotifications,
  formatNotificationTimestamp,
  getNotificationTargetRoute,
} from '../utils/notificationHelpers.ts';

test('countUnreadNotifications counts unread items accurately', () => {
  assert.equal(countUnreadNotifications([]), 0);
  assert.equal(countUnreadNotifications(null), 0);
  assert.equal(
    countUnreadNotifications([
      { is_read: false, related_appointment_id: 'a1' },
      { is_read: true, related_appointment_id: 'a2' },
      { is_read: false, related_appointment_id: null },
    ]),
    2
  );
});

test('getNotificationTargetRoute resolves appointment detail routes safely', () => {
  assert.equal(
    getNotificationTargetRoute({ is_read: false, related_appointment_id: 'appt-123' }),
    '/appointments/appt-123'
  );
  assert.equal(getNotificationTargetRoute({ is_read: false, related_appointment_id: null }), null);
  assert.equal(getNotificationTargetRoute({ is_read: false, related_appointment_id: '   ' }), null);
  assert.equal(getNotificationTargetRoute(null), null);
});

test('formatNotificationTimestamp handles valid and invalid timestamps safely', () => {
  assert.equal(formatNotificationTimestamp(null), '');
  assert.equal(formatNotificationTimestamp('not-a-date'), '');
  assert.ok(formatNotificationTimestamp('2026-11-29T10:30:00Z').length > 0);
});
