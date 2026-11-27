import React from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { Colors } from '../../constants/colors';
import { Button } from './Button';

export const LoadingView: React.FC<{ message?: string }> = ({ message = 'Loading...' }) => (
  <View style={styles.center}>
    <ActivityIndicator size="large" color={Colors.primaryNavy} />
    <Text style={styles.sub}>{message}</Text>
  </View>
);

export const ErrorView: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <View style={styles.center}>
    <Text style={styles.title}>Something went wrong</Text>
    <Text style={styles.sub}>{message}</Text>
    {onRetry && <Button title="Try Again" onPress={onRetry} style={{ marginTop: 14, minWidth: 140 }} />}
  </View>
);

export const EmptyView: React.FC<{ title: string; subtitle?: string }> = ({ title, subtitle }) => (
  <View style={styles.center}>
    <Text style={styles.title}>{title}</Text>
    {subtitle && <Text style={styles.sub}>{subtitle}</Text>}
  </View>
);

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  title: {
    fontSize: 16,
    fontWeight: '700',
    color: Colors.text,
    textAlign: 'center',
  },
  sub: {
    fontSize: 13.5,
    color: Colors.secondaryText,
    textAlign: 'center',
    marginTop: 6,
  },
});
