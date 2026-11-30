import React, { useEffect } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { isTokenExpired } from '../utils/errorHelpers';

export const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, token, logout } = useAuthStore();
  const expired = isTokenExpired(token);

  useEffect(() => {
    if (isAuthenticated && expired) {
      logout();
    }
  }, [isAuthenticated, expired, logout]);

  if (!isAuthenticated || !token || expired) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};
