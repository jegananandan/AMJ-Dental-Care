import React, { useCallback, useEffect, useState } from 'react';
import {
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Appointment } from '../../types';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { EmptyView, ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { formatTime12h } from '../../utils/timeFormat';

export default function AppointmentsScreen() {
  const router = useRouter();
  const [tab, setTab] = useState<'upcoming' | 'history'>('upcoming');
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setError('');
    try {
      const res = await api.get<Appointment[]>('/appointments');
      setAppointments(res.data);
    } catch {
      setError('Unable to load appointments.');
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

  const filtered = appointments.filter((a) =>
    tab === 'upcoming'
      ? ['pending', 'approved', 'rescheduled'].includes(a.status)
      : ['completed', 'rejected', 'cancelled', 'no_show'].includes(a.status)
  );

  if (loading) return <LoadingView message="Loading appointments..." />;
  if (error) return <ErrorView message={error} onRetry={load} />;

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.header}>
        <Text style={styles.title}>My Appointments</Text>
        <View style={styles.tabs}>
          {(['upcoming', 'history'] as const).map((t) => (
            <TouchableOpacity
              key={t}
              style={[styles.tabBtn, tab === t && styles.tabBtnActive]}
              onPress={() => setTab(t)}
            >
              <Text style={[styles.tabText, tab === t && styles.tabTextActive]}>
                {t === 'upcoming' ? 'Upcoming' : 'History'}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      <FlatList
        data={filtered}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        ListEmptyComponent={
          <EmptyView
            title={tab === 'upcoming' ? 'No upcoming appointments' : 'No appointment history'}
            subtitle="Pull down to refresh or book a new visit."
          />
        }
        renderItem={({ item }) => (
          <TouchableOpacity onPress={() => router.push(`/appointments/${item.id}`)}>
            <Card style={{ gap: 6 }}>
              <View style={styles.rowBetween}>
                <Text style={styles.svc}>{item.service_name || 'Dental Consultation'}</Text>
                <StatusBadge status={item.status} />
              </View>
              <Text style={styles.meta}>Doctor: {item.specialist_name || 'To be assigned'}</Text>
              <Text style={styles.meta}>
                {item.appointment_date} · {formatTime12h(item.appointment_time)}
              </Text>
              <Text style={styles.idText}>ID: {item.id.slice(0, 8)}</Text>
            </Card>
          </TouchableOpacity>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.background },
  header: { padding: 16, paddingBottom: 8 },
  title: { fontSize: 22, fontWeight: '800', color: Colors.text, marginBottom: 12 },
  tabs: {
    flexDirection: 'row',
    backgroundColor: Colors.white,
    borderRadius: 10,
    padding: 4,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  tabBtn: { flex: 1, paddingVertical: 8, alignItems: 'center', borderRadius: 8 },
  tabBtnActive: { backgroundColor: Colors.primaryNavy },
  tabText: { fontWeight: '700', fontSize: 13.5, color: Colors.secondaryText },
  tabTextActive: { color: Colors.white },
  list: { padding: 16, gap: 12, flexGrow: 1 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  svc: { fontSize: 15.5, fontWeight: '700', color: Colors.text, flex: 1 },
  meta: { fontSize: 13, color: Colors.secondaryText },
  idText: { fontSize: 11.5, color: Colors.secondaryText, fontFamily: 'monospace' },
});
