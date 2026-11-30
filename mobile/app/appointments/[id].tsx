import React, { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import * as Linking from 'expo-linking';
import api from '../../services/api';
import { API_BASE_URL } from '../../constants/api';
import { Colors } from '../../constants/colors';
import { Appointment } from '../../types';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { formatTime12h } from '../../utils/timeFormat';

export default function AppointmentDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [appt, setAppt] = useState<Appointment | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    setLoading(true);
    try {
      const res = await api.get<Appointment>(`/appointments/${id}`);
      setAppt(res.data);
    } catch {
      setError('Could not load appointment details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleCancel = () => {
    Alert.alert('Cancel Appointment', 'Are you sure you want to cancel this appointment?', [
      { text: 'No', style: 'cancel' },
      {
        text: 'Yes, Cancel',
        style: 'destructive',
        onPress: async () => {
          try {
            await api.delete(`/appointments/${id}`);
            Alert.alert('Cancelled', 'Your appointment has been cancelled.');
            router.back();
          } catch {
            Alert.alert('Error', 'Unable to cancel appointment.');
          }
        },
      },
    ]);
  };

  const handleDownloadPdf = async () => {
    if (!appt) return;
    setDownloadingPdf(true);
    try {
      const res = await api.post<{ download_token: string }>(`/appointments/${appt.id}/pdf-token`);
      const url = `${API_BASE_URL}/appointments/${appt.id}/pdf?download_token=${encodeURIComponent(
        res.data.download_token
      )}`;
      await Linking.openURL(url);
    } catch {
      Alert.alert('Error', 'Unable to download clinic PDF right now.');
    } finally {
      setDownloadingPdf(false);
    }
  };

  if (loading) return <LoadingView />;
  if (error || !appt) return <ErrorView message={error || 'Not found'} onRetry={load} />;

  return (
    <View style={{ flex: 1, backgroundColor: Colors.background }}>
      <Stack.Screen
        options={{
          headerShown: true,
          title: 'Appointment Details',
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
        }}
      />
      <ScrollView contentContainerStyle={{ padding: 16, gap: 14 }}>
        <Card style={{ gap: 10 }}>
          <View style={styles.rowBetween}>
            <Text style={styles.title}>{appt.service_name || 'Dental Consultation'}</Text>
            <StatusBadge status={appt.status} />
          </View>
          <Text style={styles.meta}>Appointment ID: {appt.id}</Text>
          <Text style={styles.meta}>Doctor: {appt.specialist_name || 'To be assigned'}</Text>
          <Text style={styles.meta}>
            Date & Time: {appt.appointment_date} at {formatTime12h(appt.appointment_time)}
          </Text>
          <Text style={styles.meta}>Duration: {appt.duration_minutes} minutes</Text>
          {appt.patient_notes ? <Text style={styles.meta}>Notes: {appt.patient_notes}</Text> : null}
          {appt.rejection_reason ? (
            <Text style={[styles.meta, { color: Colors.error }]}>
              Reason: {appt.rejection_reason}
            </Text>
          ) : null}
        </Card>

        {['approved', 'rejected', 'rescheduled'].includes(appt.status) && (
          <Button
            title="Download Clinic PDF"
            variant="secondary"
            loading={downloadingPdf}
            onPress={handleDownloadPdf}
          />
        )}

        {['pending', 'approved', 'rescheduled'].includes(appt.status) && (
          <Button title="Cancel Appointment" variant="danger" onPress={handleCancel} />
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  title: { fontSize: 17, fontWeight: '800', color: Colors.text, flex: 1 },
  meta: { fontSize: 14, color: Colors.secondaryText },
});
