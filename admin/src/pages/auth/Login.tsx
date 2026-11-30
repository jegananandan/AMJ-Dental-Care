import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import logoSvg from '../../assets/logo.svg';
import { authService } from '../../services/authService';
import { useAuthStore } from '../../store/authStore';
import { getLoginErrorMessage } from '../../utils/errorHelpers';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password) {
      setError('Please enter your admin email and password.');
      return;
    }
    setLoading(true);
    try {
      const data = await authService.login(email.trim(), password);
      setAuth(data.access_token, data.admin);
      toast.success('Welcome back to AMJ Dental Care');
      navigate('/dashboard');
    } catch (err: unknown) {
      setError(getLoginErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div style={{ textAlign: 'center', marginBottom: 24 }}>
          <img src={logoSvg} alt="AMJ Dental Care" style={{ width: 64, height: 64, marginBottom: 12 }} />
          <h1 style={{ fontSize: 22, marginBottom: 4 }}>AMJ Dental Care</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Clinic Administration Portal
          </p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="admin-email">Email Address</label>
            <input
              id="admin-email"
              type="email"
              className="input"
              placeholder="admin@amjdentalcare.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="admin-password">Password</label>
            <input
              id="admin-password"
              type="password"
              className="input"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>

          {error && (
            <div className="form-error" style={{ marginBottom: 12, fontWeight: 500 }}>
              {error}
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%', padding: '11px 16px' }}
            disabled={loading}
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
};
