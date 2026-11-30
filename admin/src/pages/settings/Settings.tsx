import React, { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { settingsService } from '../../services/settingsService';
import { ClinicSettings } from '../../types';
import { Loading } from '../../components/ui/Loading';
import { ErrorState } from '../../components/ui/ErrorState';

export const SettingsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data, isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ['admin-clinic-settings'],
    queryFn: settingsService.get,
  });

  const [form, setForm] = useState<ClinicSettings>({
    clinic_name: 'AMJ Dental Care',
    address: '',
    phone: '',
    email: '',
    whatsapp_number: '',
    maps_url: '',
    emergency_contact: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (data) {
      setForm({
        clinic_name: data.clinic_name || 'AMJ Dental Care',
        address: data.address || '',
        phone: data.phone || '',
        email: data.email || '',
        whatsapp_number: data.whatsapp_number || '',
        maps_url: data.maps_url || '',
        emergency_contact: data.emergency_contact || '',
      });
    }
  }, [data]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await settingsService.update(form);
      toast.success('Clinic settings saved');
      qc.invalidateQueries({ queryKey: ['admin-clinic-settings'] });
    } catch {
      toast.error('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  if (isLoading) return <Loading />;
  if (isError) {
    return (
      <div className="card">
        <ErrorState
          title="Unable to load clinic settings"
          onRetry={() => refetch()}
          isRetrying={isFetching}
        />
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: 22 }}>Clinic Settings</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Configure clinic contact details shown in the mobile app and PDF documents
          </p>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 680 }}>
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label className="form-label">Clinic Name</label>
            <input
              className="input"
              value={form.clinic_name}
              onChange={(e) => setForm({ ...form, clinic_name: e.target.value })}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Address</label>
            <textarea
              className="textarea"
              rows={2}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
            />
          </div>
          <div className="form-grid-2">
            <div className="form-group">
              <label className="form-label">Phone Number</label>
              <input
                className="input"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">WhatsApp Number</label>
              <input
                className="input"
                value={form.whatsapp_number || ''}
                onChange={(e) => setForm({ ...form, whatsapp_number: e.target.value })}
              />
            </div>
          </div>
          <div className="form-grid-2">
            <div className="form-group">
              <label className="form-label">Email</label>
              <input
                type="email"
                className="input"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Emergency Contact</label>
              <input
                className="input"
                value={form.emergency_contact || ''}
                onChange={(e) => setForm({ ...form, emergency_contact: e.target.value })}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Google Maps URL</label>
            <input
              className="input"
              value={form.maps_url || ''}
              onChange={(e) => setForm({ ...form, maps_url: e.target.value })}
              placeholder="https://maps.google.com/?q=..."
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving...' : 'Save Clinic Settings'}
          </button>
        </form>
      </div>
    </div>
  );
};
