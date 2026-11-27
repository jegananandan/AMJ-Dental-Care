import React from 'react';

export const Loading: React.FC<{ text?: string }> = ({ text = 'Loading...' }) => (
  <div style={{ padding: '48px 16px', textAlign: 'center', color: 'var(--text-secondary)' }}>
    {text}
  </div>
);

export const EmptyState: React.FC<{ title: string; subtitle?: string }> = ({ title, subtitle }) => (
  <div style={{ padding: '48px 16px', textAlign: 'center', color: 'var(--text-secondary)' }}>
    <div style={{ fontWeight: 600, color: 'var(--text)', marginBottom: 4 }}>{title}</div>
    {subtitle && <div style={{ fontSize: 13 }}>{subtitle}</div>}
  </div>
);
