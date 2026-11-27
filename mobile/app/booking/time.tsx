import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { TimeSlot } from '../../types';
import { EmptyView, ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { useBookingStore } from '../../store/bookingStore';
import { formatTime12h } from '../../utils/timeFormat';

export default function SelectTimeScreen() {
  const router = useRouter();
  const { service, specialist, appointmentDate, setTime } = useBookingStore();
  const [slots, setSlots] = useState<TimeSlot[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSlots = async () => {
    if (!service || !appointmentDate) return;
    setError('');
    setLoading(true);
    try {
      const params = new URLSearchParams({
        appointment_date: appointmentDate,
        service_id: service.id,
      });
      if (specialist?.id) params.append('specialist_id', specialist.id);
      const res = await api.get<TimeSlot[]>(`/appointments/slots?${params.toString()}`);
      setSlots(res.data);
    } catch {
      setError('Unable to load available time slots.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSlots();
  }, [appointmentDate, service, specialist]);

  if (loading) return <LoadingView message="Checking available slots..." />;
  if (error) return <ErrorView message={error} onRetry={loadSlots} />;

  const available = slots.filter((s) => s.is_available);
  if (available.length === 0) {
    return (
      <EmptyView
        title="No slots available on this date"
        subtitle="Please go back and choose another date."
      />
    );
  }

  const morning = slots.filter((s) => parseInt(s.time.split(':')[0], 10) < 13);
  const evening = slots.filter((s) => parseInt(s.time.split(':')[0], 10) >= 13);

  const renderSection = (title: string, list: TimeSlot[]) =>
    list.length > 0 ? (
      <View style={{ marginBottom: 20 }}>
        <Text style={styles.sectionTitle}>{title}</Text>
        <View style={styles.grid}>
          {list.map((slot) => (
            <TouchableOpacity
              key={slot.time}
              disabled={!slot.is_available}
              style={[styles.slotBtn, !slot.is_available && styles.slotDisabled]}
              onPress={() => {
                setTime(slot.time);
                router.push('/booking/details');
              }}
            >
              <Text style={[styles.slotText, !slot.is_available && styles.slotTextDisabled]}>
                {formatTime12h(slot.time)}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>
    ) : null;

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 16 }}>
      <Text style={styles.dateHeading}>Available Slots for {appointmentDate}</Text>
      {renderSection('Morning Session (9:00 AM – 12:00 PM)', morning)}
      {renderSection('Evening Session (4:00 PM – 9:00 PM)', evening)}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  dateHeading: { fontSize: 16, fontWeight: '800', color: Colors.text, marginBottom: 16 },
  sectionTitle: { fontSize: 14, fontWeight: '700', color: Colors.primaryNavy, marginBottom: 10 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  slotBtn: {
    width: '30%',
    paddingVertical: 12,
    borderRadius: 8,
    backgroundColor: Colors.white,
    borderWidth: 1.5,
    borderColor: Colors.primaryNavy,
    alignItems: 'center',
  },
  slotDisabled: { borderColor: Colors.border, backgroundColor: '#EDF1F7', opacity: 0.5 },
  slotText: { fontWeight: '700', color: Colors.primaryNavy, fontSize: 14 },
  slotTextDisabled: { color: Colors.secondaryText },
});
