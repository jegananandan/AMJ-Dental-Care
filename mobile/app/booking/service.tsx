import React, { useEffect, useState } from 'react';
import { FlatList, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { DentalService } from '../../types';
import { Card } from '../../components/ui/Card';
import { ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { useBookingStore } from '../../store/bookingStore';

export default function SelectServiceScreen() {
  const router = useRouter();
  const setService = useBookingStore((s) => s.setService);
  const [services, setServices] = useState<DentalService[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    setLoading(true);
    try {
      const res = await api.get<DentalService[]>('/services');
      setServices(res.data);
    } catch {
      setError('Could not load services.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingView message="Loading services..." />;
  if (error) return <ErrorView message={error} onRetry={load} />;

  return (
    <View style={styles.container}>
      <FlatList
        data={services}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <TouchableOpacity
            onPress={() => {
              setService(item);
              router.push('/booking/date');
            }}
          >
            <Card style={{ gap: 4 }}>
              <Text style={styles.name}>{item.name}</Text>
              {item.description ? <Text style={styles.desc}>{item.description}</Text> : null}
              <Text style={styles.meta}>
                {item.estimated_duration_minutes} mins ·{' '}
                {item.price != null ? `₹${item.price}` : 'Price available upon consultation.'}
              </Text>
            </Card>
          </TouchableOpacity>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  list: { padding: 16, gap: 10 },
  name: { fontSize: 15.5, fontWeight: '700', color: Colors.text },
  desc: { fontSize: 13, color: Colors.secondaryText },
  meta: { fontSize: 12.5, color: Colors.brightCyan, fontWeight: '600', marginTop: 4 },
});
