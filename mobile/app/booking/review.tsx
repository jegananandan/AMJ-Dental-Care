import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Specialist } from '../../types';
import { useAuthStore } from '../../store/authStore';
import { useBookingStore } from '../../store/bookingStore';
import { formatTime12h } from '../../utils/timeFormat';
import { getApiErrorMessage } from '../../utils/error';

export default function ReviewBookingScreen() {
  const router = useRouter();
  const refreshUser = useAuthStore((s) => s.refreshUser);
  const {
    service,
    specialist,
    appointmentDate,
    appointmentTime,
    patientFullName,
    patientDob,
    patientAge,
    patientGender,
    patientMobile,
    patientNotes,
    setSpecialist,
  } = useBookingStore();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  // Auto-assign the clinic's single doctor (Dr. Jayasree)
  useEffect(() => {
    if (!specialist) {
      api
        .get<Specialist[]>('/specialists')
        .then((res) => {
          const jay =
            res.data.find((s) => s.full_name.toLowerCase().includes('jayasree')) || res.data[0];
          if (jay) setSpecialist(jay);
        })
        .catch(() => {});
    }
  }, [specialist, setSpecialist]);

  const handleSubmit = async () => {
    if (!service || !appointmentDate || !appointmentTime) return;
    setError('');
    setSubmitting(true);
    try {
      let assigned = specialist;
      if (!assigned) {
        const spRes = await api.get<Specialist[]>('/specialists');
        assigned =
          spRes.data.find((s) => s.full_name.toLowerCase().includes('jayasree')) || spRes.data[0] || null;
        if (assigned) setSpecialist(assigned);
      }

      const formattedTime = appointmentTime.length === 5 ? `${appointmentTime}:00` : appointmentTime;
      const res = await api.post('/appointments', {
        service_id: service.id,
        specialist_id: assigned?.id || null,
        appointment_date: appointmentDate,
        appointment_time: formattedTime,
        patient_notes: patientNotes || null,
        patient_full_name: patientFullName || null,
        patient_dob: patientDob || null,
        patient_age: patientAge,
        patient_gender: patientGender || null,
        patient_mobile_number: patientMobile || null,
      });

      refreshUser().catch(() => {});

      router.replace({
        pathname: '/booking/confirmation',
        params: {
          appointmentId: res.data.id,
          serviceName: service.name,
          specialistName: assigned?.full_name || 'Dr. Jayasree',
          date: appointmentDate,
          time: appointmentTime,
        },
      });
    } catch (err: any) {
      setError(getApiErrorMessage(err, 'Could not submit appointment. Please try another slot.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16, gap: 14 }}>
      <Card style={{ gap: 10 }}>
        <Text style={styles.heading}>Appointment Summary</Text>
        <View style={styles.row}>
          <Text style={styles.k}>Service</Text>
          <Text style={styles.v}>{service?.name}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Doctor</Text>
          <Text style={styles.v}>{specialist?.full_name || 'Dr. Jayasree'}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Date</Text>
          <Text style={styles.v}>{appointmentDate}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Time</Text>
          <Text style={styles.v}>{formatTime12h(appointmentTime)}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Duration</Text>
          <Text style={styles.v}>{service?.estimated_duration_minutes} mins</Text>
        </View>
      </Card>

      <Card style={{ gap: 10 }}>
        <Text style={styles.heading}>Patient Details</Text>
        <View style={styles.row}>
          <Text style={styles.k}>Full Name</Text>
          <Text style={styles.v}>{patientFullName || '—'}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Date of Birth</Text>
          <Text style={styles.v}>
            {patientDob || '—'} {patientAge !== null ? `(${patientAge} yrs)` : ''}
          </Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Gender</Text>
          <Text style={styles.v}>{patientGender || '—'}</Text>
        </View>
        <View style={styles.row}>
          <Text style={styles.k}>Mobile</Text>
          <Text style={styles.v}>{patientMobile || '—'}</Text>
        </View>
        {patientNotes ? (
          <View style={styles.row}>
            <Text style={styles.k}>Symptoms</Text>
            <Text style={styles.v}>{patientNotes}</Text>
          </View>
        ) : null}
      </Card>

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Button title="Submit Appointment Request" onPress={handleSubmit} loading={submitting} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  heading: { fontSize: 16.5, fontWeight: '800', color: Colors.text, marginBottom: 4 },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 6,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  k: { color: Colors.secondaryText, fontWeight: '600', fontSize: 13.5 },
  v: { color: Colors.text, fontWeight: '700', fontSize: 13.5, maxWidth: '60%', textAlign: 'right' },
  error: { color: Colors.error, textAlign: 'center', fontWeight: '600' },
});
