import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import {
  Bell,
  Calendar,
  Clock,
  ClipboardList,
  Home,
  LogOut,
  Menu,
  Newspaper,
  Settings,
  Stethoscope,
  Users,
} from 'lucide-react';
import toast from 'react-hot-toast';
import logoSvg from '../assets/logo.svg';
import { useAuthStore } from '../store/authStore';
import { useNotificationStore } from '../store/notificationStore';
import { notificationService } from '../services/notificationService';
import { authService } from '../services/authService';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: Home },
  { to: '/appointments', label: 'Appointments', icon: Calendar },
  { to: '/patients', label: 'Patients', icon: Users },
  { to: '/specialists', label: 'Specialists', icon: Stethoscope },
  { to: '/services', label: 'Services', icon: ClipboardList },
  { to: '/activities', label: 'Our Activities', icon: Newspaper },
  { to: '/schedule', label: 'Schedule', icon: Clock },
  { to: '/notifications', label: 'Notifications', icon: Bell, showBadge: true },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AdminLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { admin, token, logout } = useAuthStore();
  const { unreadCount, setUnreadCount, incrementUnread } = useNotificationStore();
  const navigate = useNavigate();
  const location = useLocation();
  const qc = useQueryClient();

  useEffect(() => {
    if (!token) return;

    authService.getMe().catch(() => {});
    notificationService.getUnreadCount().then(setUnreadCount).catch(() => {});

    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const wsUrl = apiUrl.replace(/^http/, 'ws') + '/ws/admin';
    let ws: WebSocket | null = null;
    let closed = false;
    let invalidateTimer: ReturnType<typeof setTimeout> | null = null;

    const scheduleCacheRefresh = () => {
      if (invalidateTimer) return;
      invalidateTimer = setTimeout(() => {
        invalidateTimer = null;
        qc.invalidateQueries({ queryKey: ['admin-appointments'] });
        qc.invalidateQueries({ queryKey: ['admin-dashboard-stats'] });
        qc.invalidateQueries({ queryKey: ['admin-notifications'] });
      }, 400);
    };

    const connect = () => {
      if (closed) return;
      try {
        ws = new WebSocket(wsUrl);
        ws.onopen = () => {
          ws?.send(JSON.stringify({ type: 'auth', token }));
        };
        ws.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            if (payload.type === 'auth_ok') return;
            incrementUnread();
            toast(payload.title || 'New clinic notification', { icon: '🔔' });
            scheduleCacheRefresh();
          } catch {
            // ignore non-json frames
          }
        };
        ws.onclose = (event) => {
          if (closed) return;
          if (event.code === 1008) {
            // Expired or invalid WS auth token: notify and log out cleanly without looping
            toast.error('Session expired. Please sign in again.');
            logout();
            navigate('/login', { replace: true });
            return;
          }
          setTimeout(connect, 5000);
        };
      } catch {
        // ignore ws errors
      }
    };

    connect();
    return () => {
      closed = true;
      if (invalidateTimer) clearTimeout(invalidateTimer);
      ws?.close();
    };
  }, [token, setUnreadCount, incrementUnread, qc, logout, navigate]);

  const handleLogout = async () => {
    try {
      await authService.logout();
    } catch {
      // ignore
    }
    logout();
    navigate('/login');
  };

  const currentTitle =
    NAV_ITEMS.find((item) => location.pathname.startsWith(item.to))?.label || 'Admin Portal';

  return (
    <div className="admin-shell">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <img src={logoSvg} alt="AMJ Dental Care" />
          <div>
            <div className="sidebar-brand-title">AMJ Dental Care</div>
            <div className="sidebar-brand-sub">Clinic Admin Portal</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map(({ to, label, icon: Icon, showBadge }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <Icon size={18} />
              <span>{label}</span>
              {showBadge && unreadCount > 0 && (
                <span className="nav-badge">{unreadCount}</span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button type="button" className="nav-item" onClick={handleLogout}>
            <LogOut size={18} />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="menu-toggle"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle Menu"
              aria-expanded={sidebarOpen}
            >
              <Menu size={20} />
            </button>
            <h2 style={{ fontSize: 18 }}>{currentTitle}</h2>
          </div>

          <div className="topbar-right">
            <button
              type="button"
              className="icon-btn"
              onClick={() => navigate('/notifications')}
              aria-label="Notifications"
            >
              <Bell size={18} />
              {unreadCount > 0 && <span className="icon-btn-dot">{unreadCount}</span>}
            </button>

            <div className="admin-chip">
              <div className="admin-avatar">
                {(admin?.full_name || 'A').charAt(0).toUpperCase()}
              </div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 13 }}>{admin?.full_name || 'AMJ Admin'}</div>
                <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                  {admin?.email || 'Administrator'}
                </div>
              </div>
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
