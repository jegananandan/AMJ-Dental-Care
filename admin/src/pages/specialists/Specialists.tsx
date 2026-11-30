import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Edit2, Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { specialistService } from '../../services/specialistService';
import { Specialist } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

const SPECIALTY_OPTIONS = [
  'General Dentist',
  'Orthodontist',
  'Oral Surgeon',
  'Endodontist',
  'Periodontist',
  'Prosthodontist',
  'Pediatric Dentist',
  'Cosmetic Dentist',
];

export const SpecialistsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: specialists = [], isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-specialists'],
    queryFn: specialistService.getAll,
  });

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Specialist | null>(null);
  const [fullName, setFullName] = useState('');
  const [specialty, setSpecialty] = useState('General Dentist');
  const [experienceYears, setExperienceYears] = useState(5);
  const [description, setDescription] = useState('');
  const [photoUrl, setPhotoUrl] = useState('');
  const [isAvailable, setIsAvailable] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Specialist | null>(null);

  const openCreate = () => {
    setEditing(null);
    setFullName('');
    setSpecialty('General Dentist');
    setExperienceYears(5);
    setDescription('');
    setPhotoUrl('');
    setIsAvailable(true);
    setModalOpen(true);
  };

  const openEdit = (sp: Specialist) => {
    setEditing(sp);
    setFullName(sp.full_name);
    setSpecialty(sp.specialty);
    setExperienceYears(sp.experience_years);
    setDescription(sp.description || '');
    setPhotoUrl(sp.photo_url || '');
    setIsAvailable(sp.is_available);
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const payload = {
        full_name: fullName,
        specialty,
        experience_years: Number(experienceYears),
        description: description || undefined,
        photo_url: photoUrl || undefined,
        is_available: isAvailable,
      };
      if (editing) {
        await specialistService.update(editing.id, payload);
        toast.success('Specialist updated');
      } else {
        await specialistService.create(payload);
        toast.success('Specialist added');
      }
      setModalOpen(false);
      qc.invalidateQueries({ queryKey: ['admin-specialists'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to save specialist');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (id: string) => {
    if (busyId) return;
    setBusyId(id);
    try {
      await specialistService.toggleAvailability(id);
      qc.invalidateQueries({ queryKey: ['admin-specialists'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to update availability');
    } finally {
      setBusyId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget || submitting) return;
    setSubmitting(true);
    try {
      await specialistService.delete(deleteTarget.id);
      toast.success('Specialist removed');
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ['admin-specialists'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to remove specialist');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Specialists</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Update placeholder profiles with actual clinic doctors and qualifications
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Specialist
        </button>
      </div>

      {isLoading ? (
        <Loading />
      ) : isError ? (
        <div className="card">
          <ErrorState
            title="Unable to load specialists"
            onRetry={() => refetch()}
            isRetrying={isFetching}
          />
        </div>
      ) : specialists.length === 0 ? (
        <div className="card"><EmptyState title="No specialists yet" /></div>
      ) : (
        <div className="cards-grid">
          {specialists.map((sp) => (
            <div className="card" key={sp.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                <div>
                  <h3 style={{ fontSize: 16 }}>{sp.full_name}</h3>
                  <div style={{ color: 'var(--cyan)', fontWeight: 600, fontSize: 13, marginTop: 2 }}>
                    {sp.specialty}
                  </div>
                  <div style={{ color: 'var(--text-secondary)', fontSize: 12, marginTop: 2 }}>
                    {sp.experience_years} years experience
                  </div>
                </div>
                <span className={`badge ${sp.is_available ? 'badge-approved' : 'badge-cancelled'}`}>
                  {sp.is_available ? 'Available' : 'Unavailable'}
                </span>
              </div>
              {sp.description && (
                <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 10 }}>
                  {sp.description}
                </p>
              )}
              <div style={{ display: 'flex', gap: 8, marginTop: 14 }}>
                <button type="button" className="btn btn-outline btn-sm" onClick={() => openEdit(sp)}>
                  <Edit2 size={13} /> Edit
                </button>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={busyId === sp.id}
                  onClick={() => handleToggle(sp.id)}
                >
                  {busyId === sp.id ? 'Updating...' : sp.is_available ? 'Set Unavailable' : 'Set Available'}
                </button>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  aria-label={`Delete ${sp.full_name}`}
                  onClick={() => setDeleteTarget(sp)}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        title={editing ? 'Edit Specialist' : 'Add Specialist'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label className="form-label">Full Name</label>
            <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
          </div>
          <div className="form-group">
            <label className="form-label">Specialty</label>
            <select className="select" value={specialty} onChange={(e) => setSpecialty(e.target.value)}>
              {SPECIALTY_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>{opt}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Experience (Years)</label>
            <input
              type="number"
              min={0}
              className="input"
              value={experienceYears}
              onChange={(e) => setExperienceYears(Number(e.target.value))}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Photo URL (optional)</label>
            <input className="input" value={photoUrl} onChange={(e) => setPhotoUrl(e.target.value)} />
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea className="textarea" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
              <input type="checkbox" checked={isAvailable} onChange={(e) => setIsAvailable(e.target.checked)} />
              <span>Available for bookings</span>
            </label>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Specialist'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!deleteTarget}
        title="Remove Specialist"
        onClose={() => !submitting && setDeleteTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setDeleteTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-danger" disabled={submitting} onClick={handleConfirmDelete}>
              {submitting ? 'Removing...' : 'Remove Specialist'}
            </button>
          </>
        }
      >
        <p style={{ margin: 0 }}>
          Remove <strong>{deleteTarget?.full_name}</strong>? This action cannot be undone.
        </p>
      </Modal>
    </div>
  );
};
