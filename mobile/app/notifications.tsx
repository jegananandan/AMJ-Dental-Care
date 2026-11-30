import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { Stack, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../services/api';
import { Colors } from '../constants/colors';
import { NotificationItem } from '../types';
import { useNotificationStore } from '../store/notificationStore';
import { EmptyView, ErrorView, LoadingView } from '../components/ui/ScreenState';
import {
  countUnreadNotifications,
  formatNotificationTimestamp,
  getNotificationTargetRoute,
} from '../utils/notificationHelpers';

export default function NotificationsScreen() {
  const router = useRouter();
  const setUnreadCount = useNotificationStore((s) => s.setUnreadCount);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [markingAll, setMarkingAll] = useState(false);

  const loadingRef = useRef(false);
  const markingIdsRef = useRef<Set<string>>(new Set());

  const loadNotifications = useCallback(
    async (isRefresh = false) => {
      if (loadingRef.current) return;
      loadingRef.current = true;
      setError('');
      if (!isRefresh && items.length === 0) {
        setLoading(true);
      }
      try {
        const res = await api.get<NotificationItem[]>('/notifications');
        setItems(res.data);
        setUnreadCount(countUnreadNotifications(res.data));
      } catch {
        setError('Unable to load notifications right now.');
      } finally {
        loadingRef.current = false;
        setLoading(false);
        setRefreshing(false);
      }
    },
    [items.length, setUnreadCount]
  );

  useEffect(() => {
    loadNotifications(false);
  }, [loadNotifications]);

  const onRefresh = () => {
    setRefreshing(true);
    loadNotifications(true);
  };

  const markSingleRead = async (notif: NotificationItem): Promise<boolean> => {
    if (notif.is_read) return true;
    if (markingIdsRef.current.has(notif.id)) return false;
    markingIdsRef.current.add(notif.id);
    try {
      await api.put(`/notifications/${notif.id}/read`);
      setItems((prev) => {
        const next = prev.map((item) =>
          item.id === notif.id ? { ...item, is_read: true } : item
        );
        setUnreadCount(countUnreadNotifications(next));
        return next;
      });
      return true;
    } catch {
      Alert.alert('Error', 'Unable to mark notification as read.');
      return false;
    } finally {
      markingIdsRef.current.delete(notif.id);
    }
  };

  const handlePressNotification = async (notif: NotificationItem) => {
    if (!notif.is_read) {
      await markSingleRead(notif);
    }
    const targetRoute = getNotificationTargetRoute(notif);
    if (targetRoute) {
      router.push(targetRoute as any);
    }
  };

  const handleMarkAllRead = async () => {
    if (markingAll || countUnreadNotifications(items) === 0) return;
    setMarkingAll(true);
    try {
      await api.put('/notifications/read-all');
      setItems((prev) => prev.map((item) => ({ ...item, is_read: true })));
      setUnreadCount(0);
    } catch {
      Alert.alert('Error', 'Unable to mark all notifications as read.');
    } finally {
      setMarkingAll(false);
    }
  };

  const unreadCount = countUnreadNotifications(items);

  return (
    <View style={styles.container}>
      <Stack.Screen
        options={{
          headerShown: true,
          title: 'Notifications',
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
          headerRight: () =>
            unreadCount > 0 ? (
              <TouchableOpacity
                onPress={handleMarkAllRead}
                disabled={markingAll}
                style={{ paddingHorizontal: 8, paddingVertical: 4 }}
              >
                <Text style={styles.headerAction}>
                  {markingAll ? 'Updating...' : 'Mark All Read'}
                </Text>
              </TouchableOpacity>
            ) : null,
        }}
      />

      {loading ? (
        <LoadingView message="Loading notifications..." />
      ) : error && items.length === 0 ? (
        <ErrorView message={error} onRetry={() => loadNotifications(false)} />
      ) : items.length === 0 ? (
        <ScrollView
          contentContainerStyle={{ flex: 1 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        >
          <EmptyView
            title="No notifications yet"
            subtitle="Appointment updates and clinic alerts will appear here."
          />
        </ScrollView>
      ) : (
        <ScrollView
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        >
          {error ? (
            <TouchableOpacity style={styles.inlineError} onPress={() => loadNotifications(true)}>
              <Text style={styles.inlineErrorText}>{error} Tap to retry.</Text>
            </TouchableOpacity>
          ) : null}

          {items.map((notif) => {
            const unread = !notif.is_read;
            const hasAppointment = Boolean(getNotificationTargetRoute(notif));
            return (
              <TouchableOpacity
                key={notif.id}
                style={[styles.card, unread ? styles.cardUnread : styles.cardRead]}
                activeOpacity={0.8}
                onPress={() => handlePressNotification(notif)}
              >
                <View style={styles.rowTop}>
                  <View style={styles.titleWrap}>
                    {unread && <View style={styles.unreadDot} />}
                    <Text style={[styles.title, unread && styles.titleUnread]} numberOfLines={2}>
                      {notif.title}
                    </Text>
                  </View>
                  {hasAppointment && (
                    <Ionicons name="chevron-forward" size={16} color={Colors.secondaryText} />
                  )}
                </View>

                <Text style={styles.message}>{notif.message}</Text>

                <View style={styles.rowBottom}>
                  <Text style={styles.timestamp}>{formatNotificationTimestamp(notif.created_at)}</Text>
                  {unread ? (
                    <TouchableOpacity
                      onPress={(e) => {
                        e.stopPropagation?.();
                        markSingleRead(notif);
                      }}
                    >
                      <Text style={styles.markReadText}>Mark as read</Text>
                    </TouchableOpacity>
                  ) : (
                    <Text style={styles.readLabel}>Read</Text>
                  )}
                </View>
              </TouchableOpacity>
            );
          })}
        </ScrollView>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  headerAction: {
    color: Colors.white,
    fontSize: 13,
    fontWeight: '700',
  },
  list: {
    padding: 16,
    gap: 10,
    paddingBottom: 28,
  },
  inlineError: {
    backgroundColor: '#FFF0F0',
    borderWidth: 1,
    borderColor: Colors.error,
    borderRadius: 10,
    padding: 10,
  },
  inlineErrorText: {
    color: Colors.error,
    fontSize: 12.5,
    fontWeight: '600',
    textAlign: 'center',
  },
  card: {
    borderRadius: 12,
    padding: 14,
    borderWidth: 1,
    gap: 6,
  },
  cardUnread: {
    backgroundColor: '#EEF6FF',
    borderColor: '#BFD8F8',
    borderLeftWidth: 4,
    borderLeftColor: Colors.brightCyan,
  },
  cardRead: {
    backgroundColor: Colors.white,
    borderColor: Colors.border,
  },
  rowTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  titleWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    flex: 1,
  },
  unreadDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: Colors.brightCyan,
  },
  title: {
    fontSize: 14.5,
    fontWeight: '600',
    color: Colors.text,
    flex: 1,
  },
  titleUnread: {
    fontWeight: '700',
    color: Colors.primaryNavy,
  },
  message: {
    fontSize: 13.5,
    color: Colors.text,
    lineHeight: 19,
  },
  rowBottom: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 4,
  },
  timestamp: {
    fontSize: 11.5,
    color: Colors.secondaryText,
  },
  markReadText: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.brightCyan,
  },
  readLabel: {
    fontSize: 11.5,
    color: Colors.secondaryText,
  },
});
