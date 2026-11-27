import React, { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { Calendar } from 'react-native-calendars';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { useBookingStore } from '../../store/bookingStore';

export default function SelectDateScreen() {
  const router = useRouter();
  const { appointmentDate, setDate } = useBookingStore();
  const [blocked, setBlocked] = useState<Record<string, any>>({});
  const todayStr = new Date().toISOString().slice(0, 10);
  const [picked, setPicked] = useState(appointmentDate || todayStr);

  useEffect(() => {
    api
      .get<{ blocked_date: string }[]>('/schedules/blocked-dates')
      .then((res) => {
        const map: Record<string, any> = {};
        res.data.forEach((b) => {
          map[b.blocked_date] = { disabled: true, disableTouchEvent: true, marked: true, dotColor: Colors.error };
        });
        setBlocked(map);
      })
      .catch(() => {});
  }, []);

  const markedDates = {
    ...blocked,
    [picked]: { selected: true, selectedColor: Colors.primaryNavy },
  };

  return (
    <View style={styles.container}>
      <Card>
        <Calendar
          minDate={todayStr}
          markedDates={markedDates}
          onDayPress={(day) => setPicked(day.dateString)}
          theme={{
            todayTextColor: Colors.brightCyan,
            arrowColor: Colors.primaryNavy,
            selectedDayBackgroundColor: Colors.primaryNavy,
          }}
        />
      </Card>

      <Card style={{ marginTop: 14 }}>
        <Text style={styles.hoursTitle}>Clinic Working Hours (Mon – Sun)</Text>
        <Text style={styles.hours}>Morning: 9:00 AM – 12:00 PM | Evening: 4:00 PM – 9:00 PM</Text>
      </Card>

      <Button
        title="View Available Time Slots"
        onPress={() => {
          setDate(picked);
          router.push('/booking/time');
        }}
        style={{ marginTop: 20 }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background, padding: 16 },
  hoursTitle: { fontSize: 13.5, fontWeight: '700', color: Colors.text },
  hours: { fontSize: 12.5, color: Colors.secondaryText, marginTop: 4 },
});
