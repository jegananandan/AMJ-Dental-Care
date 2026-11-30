import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { AmjLogo } from '../../components/ui/AmjLogo';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { useAuthStore } from '../../store/authStore';
import { useNotificationStore } from '../../store/notificationStore';
import { Appointment, DentalService, NotificationItem, Specialist } from '../../types';
import { countUnreadNotifications } from '../../utils/notificationHelpers';
import { formatTime12h } from '../../utils/timeFormat';

export default function HomeScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const unreadCount = useNotificationStore((s) => s.unreadCount);
  const setUnreadCount = useNotificationStore((s) => s.setUnreadCount);
  const [services, setServices] = useState<DentalService[]>([]);
  const [specialists, setSpecialists] = useState<Specialist[]>([]);
  const [upcoming, setUpcoming] = useState<Appointment | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const unreadFetchRef = useRef(false);

  const refreshUnreadCount = useCallback(async () => {
    if (unreadFetchRef.current) return;
    unreadFetchRef.current = true;
    try {
      const res = await api.get<NotificationItem[]>('/notifications');
      setUnreadCount(countUnreadNotifications(res.data));
    } catch {
      // keep previous count if offline
    } finally {
      unreadFetchRef.current = false;
    }
  }, [setUnreadCount]);

  const loadData = useCallback(async () => {
    try {
      const [svcRes, specRes, apptRes] = await Promise.all([
        api.get<DentalService[]>('/services'),
        api.get<Specialist[]>('/specialists'),
        api.get<Appointment[]>('/appointments'),
      ]);
      setServices(svcRes.data.slice(0, 5));
      setSpecialists(specRes.data.slice(0, 5));
      const next = apptRes.data.find((a) =>
        ['approved', 'pending', 'rescheduled'].includes(a.status)
      );
      setUpcoming(next || null);
    } catch {
      // silent fallback on home
    }
    await refreshUnreadCount();
  }, [refreshUnreadCount]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useFocusEffect(
    useCallback(() => {
      refreshUnreadCount();
    }, [refreshUnreadCount])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  const patientName = user?.profile?.full_name || 'Patient';

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        {/* Header */}
        <View style={styles.header}>
          <View style={styles.headerLeft}>
            <AmjLogo size={42} />
            <View>
              <Text style={styles.greeting}>Hello, {patientName}</Text>
              <Text style={styles.subGreeting}>Let&apos;s take care of your smile.</Text>
            </View>
          </View>
          <View style={styles.headerIcons}>
            <TouchableOpacity
              style={styles.iconBtn}
              onPress={() => router.push('/notifications' as any)}
              accessibilityLabel="Notifications"
            >
              <Ionicons name="notifications-outline" size={20} color={Colors.primaryNavy} />
              {unreadCount > 0 && (
                <View style={styles.badge}>
                  <Text style={styles.badgeText}>{unreadCount > 99 ? '99+' : unreadCount}</Text>
                </View>
              )}
            </TouchableOpacity>
            <TouchableOpacity style={styles.iconBtn} onPress={() => router.push('/(tabs)/profile')}>
              <Ionicons name="person-outline" size={20} color={Colors.primaryNavy} />
            </TouchableOpacity>
          </View>
        </View>

        {/* Hero Banner */}
        <View style={styles.hero}>
          <Text style={styles.heroTitle}>Your smile deserves the best care.</Text>
          <Text style={styles.heroSub}>
            Book your dental consultation with our experienced specialists.
          </Text>
          <TouchableOpacity
            style={styles.heroBtn}
            onPress={() => router.push('/booking/service')}
          >
            <Text style={styles.heroBtnText}>Book Appointment</Text>
          </TouchableOpacity>
        </View>

        {/* Quick Actions */}
        <Text style={styles.sectionTitle}>Quick Actions</Text>
        <View style={styles.quickGrid}>
          {[
            { label: 'Book Visit', icon: 'calendar-outline', route: '/booking/service' },
            { label: 'Appointments', icon: 'time-outline', route: '/(tabs)/appointments' },
            { label: 'Specialists', icon: 'people-outline', route: '/specialists' },
            { label: 'Services', icon: 'medkit-outline', route: '/(tabs)/services' },
            { label: 'Activities', icon: 'newspaper-outline', route: '/activities' },
            { label: 'Contact Clinic', icon: 'call-outline', route: '/clinic' },
          ].map((item) => (
            <TouchableOpacity
              key={item.label}
              style={styles.quickCard}
              onPress={() => router.push(item.route as any)}
            >
              <Ionicons name={item.icon as any} size={22} color={Colors.primaryNavy} />
              <Text style={styles.quickLabel}>{item.label}</Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Upcoming Appointment */}
        <Text style={styles.sectionTitle}>Upcoming Appointment</Text>
        <Card>
          {upcoming ? (
            <View>
              <View style={styles.rowBetween}>
                <Text style={styles.cardTitle}>{upcoming.service_name || 'Dental Consultation'}</Text>
                <StatusBadge status={upcoming.status} />
              </View>
              <Text style={styles.cardSub}>
                Doctor: {upcoming.specialist_name || 'To be assigned'}
              </Text>
              <Text style={styles.cardSub}>
                Date: {upcoming.appointment_date} · {formatTime12h(upcoming.appointment_time)}
              </Text>
              <Button
                title="View Appointment"
                variant="secondary"
                onPress={() => router.push(`/appointments/${upcoming.id}`)}
                style={{ marginTop: 12, height: 42 }}
              />
            </View>
          ) : (
            <View>
              <Text style={styles.cardSub}>You don&apos;t have any upcoming appointments.</Text>
              <Button
                title="Book Your Visit"
                onPress={() => router.push('/booking/service')}
                style={{ marginTop: 12, height: 42 }}
              />
            </View>
          )}
        </Card>

        {/* Services Preview */}
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Our Services</Text>
          <TouchableOpacity onPress={() => router.push('/(tabs)/services')}>
            <Text style={styles.seeAll}>See All</Text>
          </TouchableOpacity>
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12 }}>
          {services.map((svc) => (
            <TouchableOpacity
              key={svc.id}
              style={styles.previewCard}
              onPress={() => router.push('/booking/service')}
            >
              <Text style={styles.previewTitle} numberOfLines={2}>{svc.name}</Text>
              <Text style={styles.previewMeta}>{svc.estimated_duration_minutes} mins</Text>
              <Text style={styles.previewPrice}>
                {svc.price != null ? `₹${svc.price}` : 'Price upon consultation'}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>

        {/* Specialists Preview */}
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Our Specialists</Text>
          <TouchableOpacity onPress={() => router.push('/specialists')}>
            <Text style={styles.seeAll}>See All</Text>
          </TouchableOpacity>
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12 }}>
          {specialists.map((sp) => (
            <TouchableOpacity
              key={sp.id}
              style={styles.previewCard}
              onPress={() => router.push(`/specialists/${sp.id}`)}
            >
              <Text style={styles.previewTitle} numberOfLines={2}>{sp.full_name}</Text>
              <Text style={[styles.previewMeta, { color: Colors.brightCyan }]}>{sp.specialty}</Text>
              <Text style={styles.previewMeta}>{sp.experience_years} yrs exp.</Text>
            </TouchableOpacity>
          ))}
        </ScrollView>

        {/* Clinic Timings */}
        <Text style={styles.sectionTitle}>Clinic Timings (Mon – Sun)</Text>
        <Card>
          <Text style={styles.timingRow}>Morning: 9:00 AM – 12:00 PM</Text>
          <Text style={styles.timingRow}>Evening: 4:00 PM – 9:00 PM</Text>
          <Text style={[styles.cardSub, { marginTop: 4 }]}>Timezone: Asia/Kolkata (IST)</Text>
        </Card>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.background },
  scroll: { padding: 16, paddingBottom: 32, gap: 14 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  headerLeft: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  greeting: { fontSize: 17, fontWeight: '800', color: Colors.text },
  subGreeting: { fontSize: 12.5, color: Colors.secondaryText },
  headerIcons: { flexDirection: 'row', gap: 8 },
  iconBtn: {
    width: 38,
    height: 38,
    borderRadius: 10,
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    position: 'relative',
  },
  badge: {
    position: 'absolute',
    top: -4,
    right: -4,
    minWidth: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: Colors.error,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
    borderWidth: 1.5,
    borderColor: Colors.white,
  },
  badgeText: {
    color: Colors.white,
    fontSize: 10,
    fontWeight: '800',
  },
  hero: {
    backgroundColor: Colors.primaryNavy,
    borderRadius: 14,
    padding: 20,
  },
  heroTitle: { color: Colors.white, fontSize: 20, fontWeight: '800' },
  heroSub: { color: '#D3E1F8', fontSize: 13.5, marginTop: 6, lineHeight: 19 },
  heroBtn: {
    marginTop: 14,
    backgroundColor: Colors.brightCyan,
    paddingVertical: 11,
    paddingHorizontal: 18,
    borderRadius: 8,
    alignSelf: 'flex-start',
  },
  heroBtnText: { color: Colors.white, fontWeight: '700', fontSize: 14 },
  sectionHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 6 },
  sectionTitle: { fontSize: 16, fontWeight: '800', color: Colors.text, marginTop: 4 },
  seeAll: { color: Colors.brightCyan, fontWeight: '700', fontSize: 13 },
  quickGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  quickCard: {
    width: '31%',
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: 10,
    paddingVertical: 14,
    alignItems: 'center',
    gap: 6,
  },
  quickLabel: { fontSize: 12, fontWeight: '600', color: Colors.text },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  cardTitle: { fontSize: 15, fontWeight: '700', color: Colors.text, flex: 1 },
  cardSub: { fontSize: 13, color: Colors.secondaryText, marginTop: 4 },
  previewCard: {
    width: 170,
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: 12,
    padding: 14,
    gap: 6,
  },
  previewTitle: { fontSize: 14, fontWeight: '700', color: Colors.text },
  previewMeta: { fontSize: 12, color: Colors.secondaryText, fontWeight: '600' },
  previewPrice: { fontSize: 12, color: Colors.primaryNavy, fontWeight: '700' },
  timingRow: { fontSize: 14, fontWeight: '700', color: Colors.text, marginBottom: 2 },
});
