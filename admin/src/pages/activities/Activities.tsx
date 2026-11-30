import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Edit2, Plus, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import api from '../../services/api';
import { activityService } from '../../services/activityService';
import { ClinicActivity } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Loading, EmptyState } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

export const ActivitiesPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: activities = [], isLoading, isError, isFetching, refetch } = useQuery<ClinicActivity[]>({
    queryKey: ['admin-activities'],
    queryFn: async () => {
      const res = await api.get('/admin/activities');
      return res.data;
    },
  });

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<ClinicActivity | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [imageUrl, setImageUrl] = useState('');
  const [activityDate, setActivityDate] = useState('');
  const [isPublished, setIsPublished] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<ClinicActivity | null>(null);

  const openCreate = () => {
    setEditing(null);
    setTitle('');
    setDescription('');
    setImageUrl('');
    setActivityDate(new Date().toISOString().slice(0, 10));
    setIsPublished(true);
    setModalOpen(true);
  };

  const openEdit = (act: ClinicActivity) => {
    setEditing(act);
    setTitle(act.title);
    setDescription(act.description || '');
    setImageUrl(act.image_url || '');
    setActivityDate(act.activity_date || '');
    setIsPublished(act.is_published);
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const payload = {
        title,
        description: description || undefined,
        image_url: imageUrl || undefined,
        activity_date: activityDate || undefined,
        is_published: isPublished,
      };
      if (editing) {
        await activityService.update(editing.id, payload);
        toast.success('Activity updated');
      } else {
        await activityService.create(payload);
        toast.success('Activity created');
      }
      setModalOpen(false);
      qc.invalidateQueries({ queryKey: ['admin-activities'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to save activity');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget || submitting) return;
    setSubmitting(true);
    try {
      await activityService.delete(deleteTarget.id);
      toast.success('Activity deleted');
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ['admin-activities'] });
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to delete activity');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Our Activities</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Publish dental awareness campaigns, patient education, and clinic updates
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Activity
        </button>
      </div>

      {isLoading ? (
        <Loading />
      ) : isError ? (
        <div className="card">
          <ErrorState
            title="Unable to load activities"
            onRetry={() => refetch()}
            isRetrying={isFetching}
          />
        </div>
      ) : activities.length === 0 ? (
        <div className="card"><EmptyState title="No activities yet" /></div>
      ) : (
        <div className="cards-grid">
          {activities.map((act) => (
            <div className="card" key={act.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{act.activity_date || ''}</span>
                <span className={`badge ${act.is_published ? 'badge-approved' : 'badge-cancelled'}`}>
                  {act.is_published ? 'Published' : 'Hidden'}
                </span>
              </div>
              <h3 style={{ fontSize: 16 }}>{act.title}</h3>
              {act.description && (
                <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 8 }}>{act.description}</p>
              )}
              <div style={{ display: 'flex', gap: 8, marginTop: 14 }}>
                <button type="button" className="btn btn-outline btn-sm" onClick={() => openEdit(act)}>
                  <Edit2 size={13} /> Edit
                </button>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  aria-label={`Delete ${act.title}`}
                  onClick={() => setDeleteTarget(act)}
                >
                  <Trash2 size={13} /> Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={modalOpen} title={editing ? 'Edit Activity' : 'Add Activity'} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label className="form-label">Title</label>
            <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required />
          </div>
          <div className="form-group">
            <label className="form-label">Date</label>
            <input type="date" className="input" value={activityDate} onChange={(e) => setActivityDate(e.target.value)} />
          </div>
          <div className="form-group">
            <label className="form-label">Image URL (optional)</label>
            <input className="input" value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} />
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea className="textarea" rows={4} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <input type="checkbox" checked={isPublished} onChange={(e) => setIsPublished(e.target.checked)} />
              <span>Published</span>
            </label>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Activity'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!deleteTarget}
        title="Delete Activity"
        onClose={() => !submitting && setDeleteTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-outline" disabled={submitting} onClick={() => setDeleteTarget(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn-danger" disabled={submitting} onClick={handleConfirmDelete}>
              {submitting ? 'Deleting...' : 'Delete Activity'}
            </button>
          </>
        }
      >
        <p style={{ margin: 0 }}>
          Delete <strong>{deleteTarget?.title}</strong>? This action cannot be undone.
        </p>
      </Modal>
    </div>
  );
};
