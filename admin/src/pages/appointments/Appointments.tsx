import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Download, Eye, RefreshCw, X } from 'lucide-react';
import toast from 'react-hot-toast';
import { appointmentService } from '../../services/appointmentService';
import { specialistService } from '../../services/specialistService';
import { Appointment } from '../../types';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { useAuthStore } from '../../store/authStore';

export const AppointmentsPage: React.FC = () => {
  const qc = useQueryClient();
  const token = useAuthStore((s) => s.token);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [specialistFilter, setSpecialistFilter] = useState('');
  const [page, setPage] = useState(1);

  const [selected, setSelected] = useState<Appointment | null>(null);
  const [approveTarget, setApproveTarget] = useState<Appointment | null>(null);
  const [approveSpecialistId, setApproveSpecialistId] = useState('');
  const [approveNotes, setApproveNotes] = useState('');

  const [rejectTarget, setRejectTarget] = useState<Appointment | null>(null);
  const [rejectReason, setRejectReason] = useState('');

  const [rescheduleTarget, setRescheduleTarget] = useState<Appointment | null>(null);
  const [newDate, setNewDate] = useState('');
  const [newTime, setNewTime] = useState('09:00');
  const [rescheduleReason, setRescheduleReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['admin-appointments', search, statusFilter, dateFilter, specialistFilter, page],
    queryFn: () =>
      appointmentService.getAll({
        search: search || undefined,
        status: statusFilter || undefined,
        date: dateFilter || undefined,
        specialist_id: specialistFilter || undefined,
        page,
        size: 20,
      }),
  });

  const { data: specialists = [] } = useQuery({
    queryKey: ['admin-specialists-list'],
    queryFn: specialistService.getAll,
  });

  const refreshAll = () => {
    qc.invalidateQueries({ queryKey: ['admin-appointments'] });
    qc.invalidateQueries({ queryKey: ['admin-dashboard-stats'] });
  };

  const handleApprove = async () => {
    if (!approveTarget) return;
    setSubmitting(true);
    try {
      await appointmentService.approve(
        approveTarget.id,
        approveSpecialistId || undefined,
        approveNotes || undefined
      );
      toast.success('Appointment approved & patient notified');
      setApproveTarget(null);
      setApproveNotes('');
      refreshAll();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to approve appointment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleReject = async () => {
    if (!rejectTarget) return;
    setSubmitting(true);
    try {
      await appointmentService.reject(rejectTarget.id, rejectReason || undefined);
      toast.success('Appointment rejected & patient notified');
      setRejectTarget(null);
      setRejectReason('');
      refreshAll();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to reject appointment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleReschedule = async () => {
    if (!rescheduleTarget || !newDate || !newTime) return;
    setSubmitting(true);
    try {
      await appointmentService.reschedule(
        rescheduleTarget.id,
        newDate,
        newTime.length === 5 ? `${newTime}:00` : newTime,
        rescheduleReason || undefined
      );
      toast.success('Appointment rescheduled & patient notified');
      setRescheduleTarget(null);
      setRescheduleReason('');
      refreshAll();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to reschedule appointment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusAction = async (id: string, action: 'complete' | 'noShow' | 'cancel') => {
    try {
      if (action === 'complete') await appointmentService.complete(id);
      if (action === 'noShow') await appointmentService.noShow(id);
      if (action === 'cancel') await appointmentService.cancel(id);
      toast.success('Appointment updated');
      refreshAll();
      setSelected(null);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Action failed');
    }
  };

  const handleRetryNotification = async (id: string) => {
    try {
      await appointmentService.retryNotification(id);
      toast.success('WhatsApp notification retried');
      refreshAll();
    } catch {
      toast.error('Retry failed');
    }
  };

  const handleDownloadPdf = async (id: string) => {
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    try {
      const res = await fetch(`${apiUrl}/appointments/${id}/pdf`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('PDF not available');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `appointment-${id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error('PDF not generated yet for this appointment');
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Appointments</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Review, approve, reject, reschedule, and track WhatsApp notifications
          </p>
        </div>
      </div>

      <div className="card">
        <div className="filter-bar">
          <input
            type="text"
            className="input"
            style={{ maxWidth: 240 }}
            placeholder="Search patient, ID, service..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
          <input
            type="date"
            className="input"
            style={{ maxWidth: 170 }}
            value={dateFilter}
            onChange={(e) => {
              setDateFilter(e.target.value);
              setPage(1);
            }}
          />
          <select
            className="select"
            style={{ maxWidth: 170 }}
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rescheduled">Rescheduled</option>
            <option value="completed">Completed</option>
            <option value="rejected">Rejected</option>
            <option value="cancelled">Cancelled</option>
            <option value="no_show">No-show</option>
          </select>
          <select
            className="select"
            style={{ maxWidth: 210 }}
            value={specialistFilter}
            onChange={(e) => {
              setSpecialistFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Specialists</option>
            {specialists.map((sp) => (
              <option key={sp.id} value={sp.id}>
                {sp.full_name}
              </option>
            ))}
          </select>
          {(search || statusFilter || dateFilter || specialistFilter) && (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => {
                setSearch('');
                setStatusFilter('');
                setDateFilter('');
                setSpecialistFilter('');
                setPage(1);
              }}
            >
              Clear
            </button>
          )}
        </div>

        {isLoading ? (
          <Loading text="Loading appointments..." />
        ) : !data || data.items.length === 0 ? (
          <EmptyState title="No appointments found" subtitle="Try adjusting your filters." />
        ) : (
          <>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Patient</th>
                    <th>Service</th>
                    <th>Specialist</th>
                    <th>Date & Time</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((appt) => (
                    <tr key={appt.id}>
                      <td style={{ fontFamily: 'monospace', fontSize: 12 }}>
                        {appt.id.slice(0, 8)}
                      </td>
                      <td>
                        <div style={{ fontWeight: 600 }}>{appt.patient?.full_name || 'Patient'}</div>
                        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                          {appt.patient?.mobile_number}
                        </div>
                      </td>
                      <td>{appt.service?.name || 'Service'}</td>
                      <td>{appt.specialist?.full_name || 'Unassigned'}</td>
                      <td>
                        {appt.appointment_date} · {appt.appointment_time.slice(0, 5)}
                      </td>
                      <td>
                        <StatusBadge status={appt.status} />
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => setSelected(appt)}
                          >
                            <Eye size={14} /> View
                          </button>
                          {(appt.status === 'pending' || appt.status === 'rescheduled') && (
                            <button
                              type="button"
                              className="btn btn-success btn-sm"
                              onClick={() => {
                                setApproveTarget(appt);
                                setApproveSpecialistId(appt.specialist_id || '');
                              }}
                            >
                              <Check size={14} /> Approve
                            </button>
                          )}
                          {(appt.status === 'pending' || appt.status === 'approved') && (
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => setRejectTarget(appt)}
                            >
                              <X size={14} /> Reject
                            </button>
                          )}
                          {appt.status !== 'cancelled' && appt.status !== 'completed' && (
                            <button
                              type="button"
                              className="btn btn-cyan btn-sm"
                              onClick={() => {
                                setRescheduleTarget(appt);
                                setNewDate(appt.appointment_date);
                                setNewTime(appt.appointment_time.slice(0, 5));
                              }}
                            >
                              Reschedule
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 16 }}>
              <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                Page {data.page} of {data.pages} ({data.total} total)
              </span>
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page >= data.pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Approve Modal */}
      <Modal
        open={!!approveTarget}
        title="Approve Appointment"
        onClose={() => setApproveTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" onClick={() => setApproveTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-success" onClick={handleApprove} disabled={submitting}>
              {submitting ? 'Approving...' : 'Confirm Approval'}
            </button>
          </>
        }
      >
        {approveTarget && (
          <div>
            <p style={{ marginTop: 0 }}>
              Approve appointment for <strong>{approveTarget.patient?.full_name || 'Patient'}</strong> on{' '}
              <strong>{approveTarget.appointment_date}</strong> at{' '}
              <strong>{approveTarget.appointment_time.slice(0, 5)}</strong>?
            </p>
            <div className="form-group">
              <label className="form-label">Assign Specialist (optional)</label>
              <select
                className="select"
                value={approveSpecialistId}
                onChange={(e) => setApproveSpecialistId(e.target.value)}
              >
                <option value="">Keep current / Unassigned</option>
                {specialists.map((sp) => (
                  <option key={sp.id} value={sp.id}>
                    {sp.full_name} ({sp.specialty})
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Admin Notes (optional)</label>
              <textarea
                className="textarea"
                rows={3}
                value={approveNotes}
                onChange={(e) => setApproveNotes(e.target.value)}
                placeholder="Instructions or notes..."
              />
            </div>
          </div>
        )}
      </Modal>

      {/* Reject Modal */}
      <Modal
        open={!!rejectTarget}
        title="Reject Appointment"
        onClose={() => setRejectTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" onClick={() => setRejectTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-danger" onClick={handleReject} disabled={submitting}>
              {submitting ? 'Rejecting...' : 'Confirm Rejection'}
            </button>
          </>
        }
      >
        <div className="form-group">
          <label className="form-label">Rejection Reason (sent to patient)</label>
          <textarea
            className="textarea"
            rows={3}
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="e.g. Specialist unavailable at requested time"
          />
        </div>
      </Modal>

      {/* Reschedule Modal */}
      <Modal
        open={!!rescheduleTarget}
        title="Reschedule Appointment"
        onClose={() => setRescheduleTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" onClick={() => setRescheduleTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-cyan" onClick={handleReschedule} disabled={submitting}>
              {submitting ? 'Rescheduling...' : 'Save Reschedule'}
            </button>
          </>
        }
      >
        <div className="form-group">
          <label className="form-label">New Date</label>
          <input type="date" className="input" value={newDate} onChange={(e) => setNewDate(e.target.value)} />
        </div>
        <div className="form-group">
          <label className="form-label">New Time</label>
          <input type="time" className="input" value={newTime} onChange={(e) => setNewTime(e.target.value)} />
        </div>
        <div className="form-group">
          <label className="form-label">Reason / Notes</label>
          <textarea
            className="textarea"
            rows={2}
            value={rescheduleReason}
            onChange={(e) => setRescheduleReason(e.target.value)}
          />
        </div>
      </Modal>

      {/* Detail Modal */}
      <Modal
        open={!!selected}
        title="Appointment Details"
        onClose={() => setSelected(null)}
      >
        {selected && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div><strong>ID:</strong> <code>{selected.id}</code></div>
            <div><strong>Status:</strong> <StatusBadge status={selected.status} /></div>
            <div><strong>Patient:</strong> {selected.patient?.full_name} ({selected.patient?.mobile_number})</div>
            <div><strong>Service:</strong> {selected.service?.name}</div>
            <div><strong>Specialist:</strong> {selected.specialist?.full_name || 'Any Available'}</div>
            <div><strong>Date & Time:</strong> {selected.appointment_date} at {selected.appointment_time.slice(0, 5)}</div>
            {selected.patient_notes && <div><strong>Patient Notes:</strong> {selected.patient_notes}</div>}
            {selected.rejection_reason && <div><strong>Rejection Reason:</strong> {selected.rejection_reason}</div>}

            <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12 }}>
              <div style={{ fontWeight: 600, marginBottom: 6 }}>WhatsApp Notification Log</div>
              {(!selected.whatsapp_logs || selected.whatsapp_logs.length === 0) ? (
                <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>No WhatsApp messages logged yet.</div>
              ) : (
                selected.whatsapp_logs.map((log) => (
                  <div key={log.id} style={{ fontSize: 12.5, padding: '6px 0', borderBottom: '1px solid var(--border)' }}>
                    <strong>{log.message_type}</strong> — {log.status.toUpperCase()} ({log.phone_number})
                    {log.error_message && <div style={{ color: 'var(--error)' }}>{log.error_message}</div>}
                  </div>
                ))
              )}
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleDownloadPdf(selected.id)}
              >
                <Download size={14} /> Download PDF
              </button>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleRetryNotification(selected.id)}
              >
                <RefreshCw size={14} /> Retry WhatsApp
              </button>
              {selected.status === 'approved' && (
                <>
                  <button
                    type="button"
                    className="btn btn-success btn-sm"
                    onClick={() => handleStatusAction(selected.id, 'complete')}
                  >
                    Mark Completed
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => handleStatusAction(selected.id, 'noShow')}
                  >
                    Mark No-Show
                  </button>
                </>
              )}
              {selected.status !== 'cancelled' && selected.status !== 'completed' && (
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={() => handleStatusAction(selected.id, 'cancel')}
                >
                  Cancel
                </button>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
