import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { useBookingStore } from '../../store/bookingStore';
import { formatTime12h } from '../../utils/timeFormat';

export default function BookingConfirmationScreen() {
  const router = useRouter();
  const reset = useBookingStore((s) => s.reset);
  const { appointmentId, serviceName, specialistName, date, time } = useLocalSearchParams<{
    appointmentId: string;
    serviceName: string;
    specialistName: string;
    date: string;
    time: string;
  }>();

  return (
    <View style={styles.container}>
      <View style={styles.iconWrap}>
        <Ionicons name="checkmark-circle" size={64} color={Colors.success} />
      </View>
      <Text style={styles.title}>Your appointment request has been submitted successfully.</Text>
      <Text style={styles.sub}>
        A confirmation PDF has been emailed to your verified email address. The clinic will review your request shortly.
      </Text>

      <Card style={{ width: '100%', gap: 8, marginTop: 20 }}>
        <Text style={styles.row}>Appointment ID: {appointmentId?.slice(0, 8)}</Text>
        <Text style={styles.row}>Service: {serviceName}</Text>
        <Text style={styles.row}>Doctor: {specialistName || 'Dr. Jayasree'}</Text>
        <Text style={styles.row}>Date: {date}</Text>
        <Text style={styles.row}>Time: {formatTime12h(time)}</Text>
        <View style={{ marginTop: 4 }}>
          <StatusBadge status="pending" />
        </View>
      </Card>

      <Button
        title="View My Appointments"
        onPress={() => {
          reset();
          router.replace('/(tabs)/appointments');
        }}
        style={{ width: '100%', marginTop: 24 }}
      />
      <Button
        title="Back to Home"
        variant="secondary"
        onPress={() => {
          reset();
          router.replace('/(tabs)');
        }}
        style={{ width: '100%', marginTop: 10 }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background, padding: 24, alignItems: 'center', justifyContent: 'center' },
  iconWrap: { marginBottom: 14 },
  title: { fontSize: 18, fontWeight: '800', color: Colors.text, textAlign: 'center' },
  sub: { fontSize: 13.5, color: Colors.secondaryText, textAlign: 'center', marginTop: 8, lineHeight: 20 },
  row: { fontSize: 14, color: Colors.text, fontWeight: '600' },
});
