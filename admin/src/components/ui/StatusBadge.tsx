import React from 'react';
import { AppointmentStatus } from '../../types';

export const StatusBadge: React.FC<{ status: AppointmentStatus | string }> = ({ status }) => {
  const label = status.replace('_', ' ');
  return <span className={`badge badge-${status}`}>{label}</span>;
};
