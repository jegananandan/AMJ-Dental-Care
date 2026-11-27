import React, { useCallback, useEffect, useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { DentalService } from '../../types';
import { Card } from '../../components/ui/Card';
import { EmptyView, ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { useBookingStore } from '../../store/bookingStore';

export default function ServicesScreen() {
  const router = useRouter();
  const setService = useBookingStore((s) => s.setService);
  const [services, setServices] = useState<DentalService[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setError('');
    try {
      const res = await api.get<DentalService[]>('/services');
      setServices(res.data);
    } catch {
      setError('Unable to load dental services.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  if (loading) return <LoadingView message="Loading dental services..." />;
  if (error) return <ErrorView message={error} onRetry={load} />;

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.header}>
        <Text style={styles.title}>Dental Services</Text>
        <Text style={styles.sub}>Select a treatment to book your visit</Text>
      </View>

      <FlatList
        data={services}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        ListEmptyComponent={<EmptyView title="No services available" />}
        renderItem={({ item }) => (
          <Card style={styles.card}>
            <View style={styles.rowBetween}>
              <Text style={styles.name}>{item.name}</Text>
              <Text style={styles.duration}>{item.estimated_duration_minutes} mins</Text>
            </View>
            {item.description ? <Text style={styles.desc}>{item.description}</Text> : null}
            <View style={[styles.rowBetween, { marginTop: 12 }]}>
              <Text style={styles.price}>
                {item.price != null ? `₹${item.price}` : 'Price available upon consultation.'}
              </Text>
              <TouchableOpacity
                style={styles.bookBtn}
                onPress={() => {
                  setService(item);
                  router.push('/booking/date');
                }}
              >
                <Text style={styles.bookBtnText}>Book</Text>
              </TouchableOpacity>
            </View>
          </Card>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.background },
  header: { padding: 16, paddingBottom: 8 },
  title: { fontSize: 22, fontWeight: '800', color: Colors.text },
  sub: { fontSize: 13, color: Colors.secondaryText, marginTop: 2 },
  list: { padding: 16, gap: 12 },
  card: { gap: 6 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  name: { fontSize: 16, fontWeight: '700', color: Colors.text, flex: 1 },
  duration: { fontSize: 12, fontWeight: '700', color: Colors.brightCyan },
  desc: { fontSize: 13, color: Colors.secondaryText, lineHeight: 19 },
  price: { fontSize: 13, fontWeight: '600', color: Colors.primaryNavy, flex: 1 },
  bookBtn: {
    backgroundColor: Colors.primaryNavy,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
  },
  bookBtnText: { color: Colors.white, fontWeight: '700', fontSize: 13 },
});
