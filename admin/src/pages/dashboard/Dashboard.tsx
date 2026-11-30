import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Calendar, CheckCircle2, Clock, Users } from 'lucide-react';
import { statsService } from '../../services/statsService';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin-dashboard-stats'],
    queryFn: statsService.getDashboard,
  });

  if (isLoading) return <Loading text="Loading dashboard statistics..." />;
  if (isError || !data) {
    return (
      <div className="card">
        <EmptyState title="Unable to load dashboard" subtitle="Check backend connection." />
        <div style={{ textAlign: 'center' }}>
          <button type="button" className="btn btn-primary" onClick={() => refetch()}>
            Retry
          </button>
        </div>
      </div>
    );
  }

  const stats = [
    {
      label: "Today's Appointments",
      value: data.today_appointments,
      icon: Calendar,
      bg: '#E8F2FF',
      color: '#0B3478',
    },
    {
      label: 'Pending Requests',
      value: data.pending_requests,
      icon: Clock,
      bg: '#FFF4E5',
      color: '#E58E26',
    },
    {
      label: 'Approved Today',
      value: data.approved_today,
      icon: CheckCircle2,
      bg: '#E6F9F2',
      color: '#19A974',
    },
    {
      label: 'Total Patients',
      value: data.total_patients,
      icon: Users,
      bg: '#E6F8FC',
      color: '#08B9D8',
    },
  ];

  const chartBars = [
    { label: 'Pending', count: data.pending_requests, color: '#E58E26' },
    { label: 'Approved', count: data.approved_today, color: '#19A974' },
    { label: 'Today Total', count: data.today_appointments, color: '#0B3478' },
  ];
  const maxBar = Math.max(1, ...chartBars.map((b) => b.count));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Clinic Overview</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Real-time summary of appointments and clinic activity
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button
            type="button"
            className="btn btn-cyan"
            onClick={() => navigate('/appointments?status=pending')}
          >
            Review Pending ({data.pending_requests})
          </button>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => navigate('/appointments')}
          >
            View All Appointments
          </button>
        </div>
      </div>

      <div className="stats-grid">
        {stats.map((s) => {
          const Icon = s.icon;
          return (
            <div className="stat-card" key={s.label}>
              <div>
                <div className="stat-label">{s.label}</div>
                <div className="stat-value">{s.value}</div>
              </div>
              <div className="stat-icon" style={{ background: s.bg, color: s.color }}>
                <Icon size={22} />
              </div>
            </div>
          );
        })}
      </div>

      <div className="dashboard-split">
        <div className="card">
          <h3 style={{ fontSize: 16, marginBottom: 14 }}>Recent Appointment Requests</h3>
          {data.recent_appointments.length === 0 ? (
            <EmptyState title="No recent appointments" subtitle="New patient bookings will appear here." />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Patient</th>
                    <th>Service</th>
                    <th>Date & Time</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_appointments.map((appt) => (
                    <tr
                      key={appt.id}
                      style={{ cursor: 'pointer' }}
                      tabIndex={0}
                      role="button"
                      aria-label={`View appointment for ${appt.patient?.full_name || 'Patient'}`}
                      onClick={() => navigate('/appointments')}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          navigate('/appointments');
                        }
                      }}
                    >
                      <td>
                        <div style={{ fontWeight: 600 }}>{appt.patient?.full_name || 'Patient'}</div>
                        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                          {appt.patient?.mobile_number || ''}
                        </div>
                      </td>
                      <td>{appt.service?.name || 'Service'}</td>
                      <td>
                        {appt.appointment_date} · {appt.appointment_time.slice(0, 5)}
                      </td>
                      <td>
                        <StatusBadge status={appt.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ fontSize: 16, marginBottom: 14 }}>Appointment Snapshot</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 12 }}>
            {chartBars.map((bar) => (
              <div key={bar.label}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6 }}>
                  <span style={{ fontWeight: 600 }}>{bar.label}</span>
                  <span>{bar.count}</span>
                </div>
                <div style={{ height: 10, background: 'var(--bg)', borderRadius: 999, overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${Math.round((bar.count / maxBar) * 100)}%`,
                      height: '100%',
                      background: bar.color,
                      borderRadius: 999,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 24, paddingTop: 16, borderTop: '1px solid var(--border)', fontSize: 13 }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>Clinic Hours (IST)</div>
            <div style={{ color: 'var(--text-secondary)' }}>Mon – Sun: 9:00 AM – 12:00 PM</div>
            <div style={{ color: 'var(--text-secondary)' }}>Evening: 4:00 PM – 9:00 PM</div>
          </div>
        </div>
      </div>
    </div>
  );
};
