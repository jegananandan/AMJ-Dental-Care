import { useAuthStore } from '../store/authStore';

export const useAuth = () => {
  const { token, admin, isAuthenticated, setAuth, logout } = useAuthStore();
  return { token, admin, isAuthenticated, setAuth, logout };
};
