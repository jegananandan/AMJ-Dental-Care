import React, { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { scheduleService } from '../../services/scheduleService';
import { ClinicSchedule } from '../../types';
import { Loading } from '../../components/ui/Loading';

const DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export const SchedulePage: React.FC = () => {
  const qc = useQueryClient();
  const { data: schedules = [], isLoading } = useQuery({
    queryKey: ['admin-clinic-schedule'],
    queryFn: scheduleService.getClinicSchedule,
  });
  const { data: blockedDates = [] } = useQuery({
    queryKey: ['admin-blocked-dates'],
    queryFn: scheduleService.getBlockedDates,
  });

  const [rows, setRows] = useState<ClinicSchedule[]>([]);
  const [blockDate, setBlockDate] = useState('');
  const [blockReason, setBlockReason] = useState('');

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
    try {
      await scheduleService.updateClinicSchedule(rows);
      toast.success('Clinic schedule updated');
      qc.invalidateQueries({ queryKey: ['admin-clinic-schedule'] });
    } catch {
      toast.error('Failed to save schedule');
    }
  };

  const handleAddBlocked = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!blockDate) return;
    try {
      await scheduleService.addBlockedDate(blockDate, blockReason || undefined);
      toast.success('Date blocked');
      setBlockDate('');
      setBlockReason('');
      qc.invalidateQueries({ queryKey: ['admin-blocked-dates'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to block date');
    }
  };

  const handleRemoveBlocked = async (id: string) => {
    await scheduleService.removeBlockedDate(id);
    toast.success('Blocked date removed');
    qc.invalidateQueries({ queryKey: ['admin-blocked-dates'] });
  };

  if (isLoading) return <Loading />;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1 style={{ fontSize: 22 }}>Clinic Schedule & Holidays</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Configure working hours (Asia/Kolkata), slot duration, and closed dates
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={handleSaveSchedule}>
          Save Weekly Schedule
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
          <button type="submit" className="btn btn-primary">
            <Plus size={15} /> Block Date
          </button>
        </form>

        {blockedDates.length === 0 ? (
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
                <button type="button" className="btn btn-danger btn-sm" onClick={() => handleRemoveBlocked(b.id)}>
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
