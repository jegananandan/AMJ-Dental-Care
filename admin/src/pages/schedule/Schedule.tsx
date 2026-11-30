import React, { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { scheduleService } from '../../services/scheduleService';
import { ClinicSchedule } from '../../types';
import { Loading } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';
import { Modal } from '../../components/ui/Modal';

const DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export const SchedulePage: React.FC = () => {
  const qc = useQueryClient();
  const { data: schedules = [], isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-clinic-schedule'],
    queryFn: scheduleService.getClinicSchedule,
  });
  const {
    data: blockedDates = [],
    isError: blockedError,
    isFetching: blockedFetching,
    refetch: refetchBlocked,
  } = useQuery({
    queryKey: ['admin-blocked-dates'],
    queryFn: scheduleService.getBlockedDates,
  });

  const [rows, setRows] = useState<ClinicSchedule[]>([]);
  const [blockDate, setBlockDate] = useState('');
  const [blockReason, setBlockReason] = useState('');
  const [savingSchedule, setSavingSchedule] = useState(false);
  const [addingBlocked, setAddingBlocked] = useState(false);
  const [removingBlocked, setRemovingBlocked] = useState(false);
  const [removeTarget, setRemoveTarget] = useState<{ id: string; blocked_date: string } | null>(null);

  useEffect(() => {
    if (schedules.length > 0) {
      setRows(
        schedules.map((s) => ({
          ...s,
          morning_start: s.morning_start?.slice(0, 5) || '09:00',
          morning_end: s.morning_end?.slice(0, 5) || '12:00',
          evening_start: s.evening_start?.slice(0, 5) || '16:00',
          evening_end: s.evening_end?.slice(0, 5) || '21:00',
        }))
      );
    }
  }, [schedules]);

  const updateRow = (idx: number, patch: Partial<ClinicSchedule>) => {
    setRows((prev) => prev.map((r, i) => (i === idx ? { ...r, ...patch } : r)));
  };

  const handleSaveSchedule = async () => {
    if (savingSchedule) return;
    setSavingSchedule(true);
    try {
      await scheduleService.updateClinicSchedule(rows);
      toast.success('Clinic schedule updated');
      qc.invalidateQueries({ queryKey: ['admin-clinic-schedule'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to save schedule');
    } finally {
      setSavingSchedule(false);
    }
  };

  const handleAddBlocked = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!blockDate || addingBlocked) return;
    setAddingBlocked(true);
    try {
      await scheduleService.addBlockedDate(blockDate, blockReason || undefined);
      toast.success('Date blocked');
      setBlockDate('');
      setBlockReason('');
      qc.invalidateQueries({ queryKey: ['admin-blocked-dates'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to block date');
    } finally {
      setAddingBlocked(false);
    }
  };

  const handleConfirmRemoveBlocked = async () => {
    if (!removeTarget || removingBlocked) return;
    setRemovingBlocked(true);
    try {
      await scheduleService.removeBlockedDate(removeTarget.id);
      toast.success('Blocked date removed');
      setRemoveTarget(null);
      qc.invalidateQueries({ queryKey: ['admin-blocked-dates'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to remove blocked date');
    } finally {
      setRemovingBlocked(false);
    }
  };

  if (isLoading) return <Loading />;
  if (isError) {
    return (
      <div className="card">
        <ErrorState
          title="Unable to load clinic schedule"
          onRetry={() => refetch()}
          isRetrying={isFetching}
        />
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1 style={{ fontSize: 22 }}>Clinic Schedule & Holidays</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Configure working hours (Asia/Kolkata), slot duration, and closed dates
          </p>
        </div>
        <button type="button" className="btn btn-primary" disabled={savingSchedule} onClick={handleSaveSchedule}>
          {savingSchedule ? 'Saving...' : 'Save Weekly Schedule'}
        </button>
      </div>

      <div className="card">
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Day</th>
                <th>Open</th>
                <th>Morning Start</th>
                <th>Morning End</th>
                <th>Evening Start</th>
                <th>Evening End</th>
                <th>Slot (mins)</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r, idx) => (
                <tr key={r.day_of_week}>
                  <td style={{ fontWeight: 600 }}>{DAY_NAMES[r.day_of_week]}</td>
                  <td>
                    <input
                      type="checkbox"
                      checked={r.is_open}
                      onChange={(e) => updateRow(idx, { is_open: e.target.checked })}
                    />
                  </td>
                  <td>
                    <input
                      type="time"
                      className="input"
                      value={r.morning_start || ''}
                      disabled={!r.is_open}
                      onChange={(e) => updateRow(idx, { morning_start: e.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="time"
                      className="input"
                      value={r.morning_end || ''}
                      disabled={!r.is_open}
                      onChange={(e) => updateRow(idx, { morning_end: e.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="time"
                      className="input"
                      value={r.evening_start || ''}
                      disabled={!r.is_open}
                      onChange={(e) => updateRow(idx, { evening_start: e.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="time"
                      className="input"
                      value={r.evening_end || ''}
                      disabled={!r.is_open}
                      onChange={(e) => updateRow(idx, { evening_end: e.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={10}
                      step={5}
                      className="input"
                      style={{ width: 85 }}
                      value={r.slot_duration_minutes}
                      onChange={(e) => updateRow(idx, { slot_duration_minutes: Number(e.target.value) })}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3 style={{ fontSize: 16, marginBottom: 12 }}>Blocked Dates & Holidays</h3>
        <form onSubmit={handleAddBlocked} style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 16 }}>
          <input
            type="date"
            className="input"
            style={{ maxWidth: 180 }}
            value={blockDate}
            onChange={(e) => setBlockDate(e.target.value)}
            required
          />
          <input
            type="text"
            className="input"
            style={{ maxWidth: 280 }}
            placeholder="Reason (e.g. Public Holiday)"
            value={blockReason}
            onChange={(e) => setBlockReason(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={addingBlocked}>
            <Plus size={15} /> {addingBlocked ? 'Blocking...' : 'Block Date'}
          </button>
        </form>

        {blockedError ? (
          <ErrorState
            title="Unable to load blocked dates"
            onRetry={() => refetchBlocked()}
            isRetrying={blockedFetching}
          />
        ) : blockedDates.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>No blocked dates configured.</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {blockedDates.map((b) => (
              <div
                key={b.id}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '10px 12px',
                  background: 'var(--bg)',
                  borderRadius: 8,
                }}
              >
                <div>
                  <strong>{b.blocked_date}</strong>
                  {b.reason && <span style={{ color: 'var(--text-secondary)', marginLeft: 10 }}>{b.reason}</span>}
                </div>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  aria-label={`Remove blocked date ${b.blocked_date}`}
                  onClick={() => setRemoveTarget({ id: b.id, blocked_date: b.blocked_date })}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={!!removeTarget}
        title="Remove Blocked Date"
        onClose={() => !removingBlocked && setRemoveTarget(null)}
        footer={
          <>
            <button
              type="button"
              className="btn btn-outline"
              disabled={removingBlocked}
              onClick={() => setRemoveTarget(null)}
            >
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-danger"
              disabled={removingBlocked}
              onClick={handleConfirmRemoveBlocked}
            >
              {removingBlocked ? 'Removing...' : 'Remove Blocked Date'}
            </button>
          </>
        }
      >
        <p style={{ margin: 0 }}>
          Remove holiday/blocked status for <strong>{removeTarget?.blocked_date}</strong>?
        </p>
      </Modal>
    </div>
  );
};
