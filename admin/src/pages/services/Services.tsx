import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Edit2, Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { serviceService } from '../../services/serviceService';
import { DentalService } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

export const ServicesPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: services = [], isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-services'],
    queryFn: serviceService.getAll,
  });

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<DentalService | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [duration, setDuration] = useState(30);
  const [price, setPrice] = useState('');
  const [isAvailable, setIsAvailable] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<DentalService | null>(null);

  const openCreate = () => {
    setEditing(null);
    setName('');
    setDescription('');
    setDuration(30);
    setPrice('');
    setIsAvailable(true);
    setModalOpen(true);
  };

  const openEdit = (svc: DentalService) => {
    setEditing(svc);
    setName(svc.name);
    setDescription(svc.description || '');
    setDuration(svc.estimated_duration_minutes);
    setPrice(svc.price != null ? String(svc.price) : '');
    setIsAvailable(svc.is_available);
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const payload = {
        name,
        description: description || undefined,
        estimated_duration_minutes: Number(duration),
        price: price ? Number(price) : undefined,
        is_available: isAvailable,
      };
      if (editing) {
        await serviceService.update(editing.id, payload);
        toast.success('Service updated');
      } else {
        await serviceService.create(payload);
        toast.success('Service added');
      }
      setModalOpen(false);
      qc.invalidateQueries({ queryKey: ['admin-services'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to save service');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (id: string) => {
    if (busyId) return;
    setBusyId(id);
    try {
      await serviceService.toggleAvailability(id);
      qc.invalidateQueries({ queryKey: ['admin-services'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to update service status');
    } finally {
      setBusyId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget || submitting) return;
    setSubmitting(true);
    try {
      await serviceService.delete(deleteTarget.id);
      toast.success('Service deleted');
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ['admin-services'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to delete service');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Dental Services</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Manage treatments, durations, and optional consultation pricing
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Service
        </button>
      </div>

      <div className="card">
        {isLoading ? (
          <Loading />
        ) : isError ? (
          <ErrorState
            title="Unable to load services"
            onRetry={() => refetch()}
            isRetrying={isFetching}
          />
        ) : services.length === 0 ? (
          <EmptyState title="No dental services found" />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Service</th>
                  <th>Duration</th>
                  <th>Price</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {services.map((svc) => (
                  <tr key={svc.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{svc.name}</div>
                      {svc.description && (
                        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{svc.description}</div>
                      )}
                    </td>
                    <td>{svc.estimated_duration_minutes} mins</td>
                    <td>{svc.price != null ? `₹${svc.price}` : 'Upon consultation'}</td>
                    <td>
                      <span className={`badge ${svc.is_available ? 'badge-approved' : 'badge-cancelled'}`}>
                        {svc.is_available ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button type="button" className="btn btn-outline btn-sm" onClick={() => openEdit(svc)}>
                          <Edit2 size={13} /> Edit
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          disabled={busyId === svc.id}
                          onClick={() => handleToggle(svc.id)}
                        >
                          {busyId === svc.id ? 'Updating...' : svc.is_available ? 'Deactivate' : 'Activate'}
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          aria-label={`Delete ${svc.name}`}
                          onClick={() => setDeleteTarget(svc)}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={modalOpen} title={editing ? 'Edit Service' : 'Add Service'} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label className="form-label">Service Name</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div className="form-group">
            <label className="form-label">Estimated Duration (minutes)</label>
            <input type="number" min={10} step={5} className="input" value={duration} onChange={(e) => setDuration(Number(e.target.value))} required />
          </div>
          <div className="form-group">
            <label className="form-label">Price in ₹ (leave blank for "Price available upon consultation")</label>
            <input type="number" min={0} className="input" value={price} onChange={(e) => setPrice(e.target.value)} />
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea className="textarea" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <input type="checkbox" checked={isAvailable} onChange={(e) => setIsAvailable(e.target.checked)} />
              <span>Active</span>
            </label>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Service'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!deleteTarget}
        title="Delete Dental Service"
        onClose={() => !submitting && setDeleteTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setDeleteTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-danger" disabled={submitting} onClick={handleConfirmDelete}>
              {submitting ? 'Deleting...' : 'Delete Service'}
            </button>
          </>
        }
      >
        <p style={{ margin: 0 }}>
          Delete <strong>{deleteTarget?.name}</strong>? This action cannot be undone.
        </p>
      </Modal>
    </div>
  );
};
