import React, { useEffect, useState } from 'react';
import { FlatList, StyleSheet, Text, View } from 'react-native';
import { Stack } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { ClinicActivity } from '../../types';
import { Card } from '../../components/ui/Card';
import { EmptyView, ErrorView, LoadingView } from '../../components/ui/ScreenState';

export default function ActivitiesScreen() {
  const [items, setItems] = useState<ClinicActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    setLoading(true);
    try {
      const res = await api.get<ClinicActivity[]>('/activities');
      setItems(res.data);
    } catch {
      setError('Unable to load clinic activities.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingView />;
  if (error) return <ErrorView message={error} onRetry={load} />;

  return (
    <View style={{ flex: 1, backgroundColor: Colors.background }}>
      <Stack.Screen
        options={{
          headerShown: true,
          title: 'Our Activities',
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
        }}
      />
      <FlatList
        data={items}
        keyExtractor={(i) => i.id}
        contentContainerStyle={{ padding: 16, gap: 12, flexGrow: 1 }}
        ListEmptyComponent={<EmptyView title="No activities published yet" />}
        renderItem={({ item }) => (
          <Card style={{ gap: 6 }}>
            {item.activity_date ? <Text style={styles.date}>{item.activity_date}</Text> : null}
            <Text style={styles.title}>{item.title}</Text>
            {item.description ? <Text style={styles.desc}>{item.description}</Text> : null}
          </Card>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  date: { fontSize: 12, color: Colors.brightCyan, fontWeight: '700' },
  title: { fontSize: 16, fontWeight: '800', color: Colors.text },
  desc: { fontSize: 13.5, color: Colors.secondaryText, lineHeight: 20 },
});
