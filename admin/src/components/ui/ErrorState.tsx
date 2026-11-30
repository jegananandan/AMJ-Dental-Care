import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

export interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  isRetrying?: boolean;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'Unable to load data',
  message = 'Please check your connection and try again.',
  onRetry,
  isRetrying = false,
}) => (
  <div style={{ padding: '48px 16px', textAlign: 'center', color: 'var(--text-secondary)' }}>
    <div style={{ display: 'inline-flex', color: 'var(--error)', marginBottom: 10 }}>
      <AlertCircle size={28} />
    </div>
    <div style={{ fontWeight: 600, color: 'var(--text)', marginBottom: 4 }}>{title}</div>
    <div style={{ fontSize: 13, marginBottom: onRetry ? 16 : 0 }}>{message}</div>
    {onRetry && (
      <button
        type="button"
        className="btn btn-primary btn-sm"
        onClick={onRetry}
        disabled={isRetrying}
      >
        <RefreshCw size={14} />
        {isRetrying ? 'Retrying...' : 'Retry'}
      </button>
    )}
  </div>
);
