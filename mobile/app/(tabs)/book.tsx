import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { useBookingStore } from '../../store/bookingStore';

export default function BookEntryScreen() {
  const router = useRouter();
  const reset = useBookingStore((s) => s.reset);

  const startBooking = () => {
    reset();
    router.push('/booking/service');
  };

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.container}>
        <Text style={styles.title}>Book an Appointment</Text>
        <Text style={styles.sub}>
          Schedule your visit at AMJ Dental Care in a few simple steps.
        </Text>

        <Card style={{ marginTop: 20, gap: 10 }}>
          <Text style={styles.step}>1. Choose Dental Service</Text>
          <Text style={styles.step}>2. Pick Date & Available Time Slot</Text>
          <Text style={styles.step}>3. Add Optional Notes</Text>
          <Text style={styles.step}>4. Confirm Visit with Dr. Jayasree</Text>
        </Card>

        <Card style={{ marginTop: 14 }}>
          <Text style={{ fontWeight: '700', color: Colors.text, marginBottom: 4 }}>
            Clinic Hours (Mon – Sun, IST)
          </Text>
          <Text style={styles.hours}>Morning: 9:00 AM – 12:00 PM</Text>
          <Text style={styles.hours}>Evening: 4:00 PM – 9:00 PM</Text>
        </Card>

        <Button title="Start Booking" onPress={startBooking} style={{ marginTop: 24 }} />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.background },
  container: { flex: 1, padding: 20 },
  title: { fontSize: 22, fontWeight: '800', color: Colors.text },
  sub: { fontSize: 13.5, color: Colors.secondaryText, marginTop: 6 },
  step: { fontSize: 14, fontWeight: '600', color: Colors.text },
  hours: { fontSize: 13.5, color: Colors.secondaryText, marginTop: 2 },
});
