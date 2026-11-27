import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { StatusColors } from '../../constants/colors';

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const bg = StatusColors[status] || '#6B7C93';
  const label = status === 'pending' ? 'Pending Approval' : status.replace('_', ' ');
  return (
    <View style={[styles.badge, { backgroundColor: bg }]}>
      <Text style={styles.text}>{label}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    alignSelf: 'flex-start',
  },
  text: {
    color: '#FFFFFF',
    fontSize: 11.5,
    fontWeight: '700',
    textTransform: 'capitalize',
  },
});
