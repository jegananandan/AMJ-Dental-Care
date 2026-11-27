import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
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
  const { admin, logout } = useAuthStore();
  const { unreadCount, setUnreadCount, incrementUnread } = useNotificationStore();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    notificationService.getUnreadCount().then(setUnreadCount).catch(() => {});

    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const wsUrl = apiUrl.replace(/^http/, 'ws') + '/ws/admin';
    let ws: WebSocket | null = null;
    let closed = false;

    const connect = () => {
      if (closed) return;
      try {
        ws = new WebSocket(wsUrl);
        ws.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            incrementUnread();
            toast(payload.title || 'New clinic notification', { icon: '🔔' });
          } catch {
            // ignore non-json frames
          }
        };
        ws.onclose = () => {
          if (!closed) setTimeout(connect, 5000);
        };
      } catch {
        // ignore ws errors
      }
    };

    connect();
    return () => {
      closed = true;
      ws?.close();
    };
  }, [setUnreadCount, incrementUnread]);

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

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="menu-toggle"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle Menu"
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
