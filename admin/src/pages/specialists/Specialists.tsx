import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Edit2, Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { specialistService } from '../../services/specialistService';
import { Specialist } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Loading, EmptyState } from '../../components/ui/Loading';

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
  const { data: specialists = [], isLoading } = useQuery({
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
    }
  };

  const handleToggle = async (id: string) => {
    try {
      await specialistService.toggleAvailability(id);
      qc.invalidateQueries({ queryKey: ['admin-specialists'] });
    } catch {
      toast.error('Failed to update availability');
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Remove this specialist?')) return;
    try {
      await specialistService.delete(id);
      toast.success('Specialist removed');
      qc.invalidateQueries({ queryKey: ['admin-specialists'] });
    } catch {
      toast.error('Failed to remove specialist');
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
                <button type="button" className="btn btn-outline btn-sm" onClick={() => handleToggle(sp.id)}>
                  {sp.is_available ? 'Set Unavailable' : 'Set Available'}
                </button>
                <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete(sp.id)}>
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
            <button type="button" className="btn btn-outline" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary">Save Specialist</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
