import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { CheckCheck } from 'lucide-react';
import toast from 'react-hot-toast';
import { notificationService } from '../../services/notificationService';
import { useNotificationStore } from '../../store/notificationStore';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

export const NotificationsPage: React.FC = () => {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { setUnreadCount } = useNotificationStore();
  const [page, setPage] = useState(1);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [markingAll, setMarkingAll] = useState(false);

  const { data, isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-notifications', page],
    queryFn: () => notificationService.getAll(page, 20),
  });

  const handleMarkRead = async (id: string) => {
    if (busyId) return;
    setBusyId(id);
    try {
      await notificationService.markAsRead(id);
      qc.invalidateQueries({ queryKey: ['admin-notifications'] });
      notificationService.getUnreadCount().then(setUnreadCount).catch(() => {});
    } catch {
      toast.error('Failed to mark notification as read');
    } finally {
      setBusyId(null);
    }
  };

  const handleMarkAll = async () => {
    if (markingAll) return;
    setMarkingAll(true);
    try {
      await notificationService.markAllRead();
      setUnreadCount(0);
      toast.success('All notifications marked as read');
      qc.invalidateQueries({ queryKey: ['admin-notifications'] });
    } catch {
      toast.error('Failed to mark all notifications as read');
    } finally {
      setMarkingAll(false);
    }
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
        <button
          type="button"
          className="btn btn-outline"
          disabled={markingAll || !data || data.items.length === 0}
          onClick={handleMarkAll}
        >
          <CheckCheck size={16} /> {markingAll ? 'Updating...' : 'Mark All Read'}
        </button>
      </div>

      <div className="card">
        {isLoading ? (
          <Loading />
        ) : isError ? (
          <ErrorState
            title="Unable to load notifications"
            onRetry={() => refetch()}
            isRetrying={isFetching}
          />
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
                <div style={{ display: 'flex', gap: 8, flexShrink: 0 }}>
                  {n.related_appointment_id && (
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => navigate('/appointments')}
                    >
                      View
                    </button>
                  )}
                  {!n.is_read && (
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busyId === n.id}
                      onClick={() => handleMarkRead(n.id)}
                    >
                      {busyId === n.id ? 'Updating...' : 'Mark Read'}
                    </button>
                  )}
                </div>
              </div>
            ))}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 10, flexWrap: 'wrap', gap: 10 }}>
              <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                Page {data.page} of {data.pages} ({data.total} total)
              </span>
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page <= 1 || isFetching}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page >= data.pages || isFetching}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
