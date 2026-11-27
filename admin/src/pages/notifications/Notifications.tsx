import React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCheck } from 'lucide-react';
import toast from 'react-hot-toast';
import { notificationService } from '../../services/notificationService';
import { useNotificationStore } from '../../store/notificationStore';
import { Loading, EmptyState } from '../../components/ui/Loading';

export const NotificationsPage: React.FC = () => {
  const qc = useQueryClient();
  const { setUnreadCount } = useNotificationStore();

  const { data, isLoading } = useQuery({
    queryKey: ['admin-notifications'],
    queryFn: () => notificationService.getAll(1, 50),
  });

  const handleMarkRead = async (id: string) => {
    await notificationService.markAsRead(id);
    qc.invalidateQueries({ queryKey: ['admin-notifications'] });
    notificationService.getUnreadCount().then(setUnreadCount).catch(() => {});
  };

  const handleMarkAll = async () => {
    await notificationService.markAllRead();
    setUnreadCount(0);
    toast.success('All notifications marked as read');
    qc.invalidateQueries({ queryKey: ['admin-notifications'] });
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Notifications</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Real-time alerts for new bookings, cancellations, and WhatsApp delivery issues
          </p>
        </div>
        <button type="button" className="btn btn-outline" onClick={handleMarkAll}>
          <CheckCheck size={16} /> Mark All Read
        </button>
      </div>

      <div className="card">
        {isLoading ? (
          <Loading />
        ) : !data || data.items.length === 0 ? (
          <EmptyState title="No notifications" subtitle="You're all caught up." />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {data.items.map((n) => (
              <div
                key={n.id}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '12px 14px',
                  borderRadius: 8,
                  border: '1px solid var(--border)',
                  background: n.is_read ? 'var(--white)' : '#F0F7FF',
                }}
              >
                <div>
                  <div style={{ fontWeight: 600 }}>{n.title}</div>
                  <div style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 2 }}>
                    {n.message}
                  </div>
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() => handleMarkRead(n.id)}
                  >
                    Mark Read
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
