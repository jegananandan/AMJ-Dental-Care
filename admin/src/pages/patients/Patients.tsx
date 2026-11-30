import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Eye } from 'lucide-react';
import { patientService } from '../../services/patientService';
import { Patient } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

export const PatientsPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Patient | null>(null);

  const { data, isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-patients', search, page],
    queryFn: () => patientService.getAll(search || undefined, page, 20),
  });

  const { data: selectedDetail } = useQuery({
    queryKey: ['admin-patient-detail', selected?.id],
    queryFn: () => patientService.getById(selected!.id),
    enabled: !!selected,
  });

  const {
    data: history = [],
    isLoading: historyLoading,
    isError: historyError,
    isFetching: historyFetching,
    refetch: refetchHistory,
  } = useQuery({
    queryKey: ['admin-patient-appointments', selected?.id],
    queryFn: () => patientService.getAppointments(selected!.id),
    enabled: !!selected,
  });

  const detail = selectedDetail || selected;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Patients</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Registered patients and appointment history
          </p>
        </div>
      </div>

      <div className="card">
        <div className="filter-bar">
          <input
            type="text"
            className="input"
            style={{ maxWidth: 300 }}
            placeholder="Search by name, mobile, or email..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
          {isFetching && !isLoading && (
            <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Updating...</span>
          )}
        </div>

        {isLoading ? (
          <Loading />
        ) : isError ? (
          <ErrorState
            title="Unable to load patients"
            onRetry={() => refetch()}
            isRetrying={isFetching}
          />
        ) : !data || data.items.length === 0 ? (
          <EmptyState title="No patients found" />
        ) : (
          <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Mobile Number</th>
                  <th>Email</th>
                  <th>Gender</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((p) => (
                  <tr key={p.id}>
                    <td style={{ fontWeight: 600 }}>{p.full_name}</td>
                    <td>{p.mobile_number}</td>
                    <td>{p.email || '—'}</td>
                    <td>{p.gender || '—'}</td>
                    <td>
                      <button type="button" className="btn btn-outline btn-sm" onClick={() => setSelected(p)}>
                        <Eye size={14} /> View History
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 16, flexWrap: 'wrap', gap: 10 }}>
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
          </>
        )}
      </div>

      <Modal open={!!selected} title="Patient Details" onClose={() => setSelected(null)}>
        {detail && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div><strong>Name:</strong> {detail.full_name}</div>
            <div><strong>Mobile:</strong> {detail.mobile_number}</div>
            <div><strong>Email:</strong> {detail.email || 'Not provided'}</div>
            <div><strong>Gender:</strong> {detail.gender || 'Not provided'}</div>
            <div><strong>Date of Birth:</strong> {detail.dob || 'Not provided'}</div>
            <div><strong>Address:</strong> {detail.address || 'Not provided'}</div>

            <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, marginTop: 6 }}>
              <div style={{ fontWeight: 600, marginBottom: 8 }}>Appointment History ({history.length})</div>
              {historyLoading ? (
                <Loading text="Loading history..." />
              ) : historyError ? (
                <ErrorState
                  title="Unable to load appointment history"
                  onRetry={() => refetchHistory()}
                  isRetrying={historyFetching}
                />
              ) : history.length === 0 ? (
                <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>No appointments yet.</div>
              ) : (
                history.map((a: any) => (
                  <div key={a.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                    <div>
                      <div style={{ fontWeight: 600 }}>{a.service?.name || a.service_name}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                        {a.appointment_date} · {String(a.appointment_time).slice(0, 5)}
                      </div>
                    </div>
                    <StatusBadge status={a.status} />
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
