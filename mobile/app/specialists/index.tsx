import React, { useEffect, useState } from 'react';
import { FlatList, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Stack, useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Specialist } from '../../types';
import { Card } from '../../components/ui/Card';
import { ErrorView, LoadingView } from '../../components/ui/ScreenState';

export default function SpecialistsListScreen() {
  const router = useRouter();
  const [items, setItems] = useState<Specialist[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    setLoading(true);
    try {
      const res = await api.get<Specialist[]>('/specialists');
      setItems(res.data);
    } catch {
      setError('Unable to load specialists.');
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
          title: 'Our Specialists',
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
        }}
      />
      <FlatList
        data={items}
        keyExtractor={(i) => i.id}
        contentContainerStyle={{ padding: 16, gap: 12 }}
        renderItem={({ item }) => (
          <TouchableOpacity onPress={() => router.push(`/specialists/${item.id}`)}>
            <Card style={{ gap: 4 }}>
              <Text style={styles.name}>{item.full_name}</Text>
              <Text style={styles.spec}>{item.specialty}</Text>
              <Text style={styles.meta}>{item.experience_years} years experience</Text>
              {item.description ? <Text style={styles.desc}>{item.description}</Text> : null}
            </Card>
          </TouchableOpacity>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  name: { fontSize: 16, fontWeight: '800', color: Colors.text },
  spec: { fontSize: 13.5, fontWeight: '700', color: Colors.brightCyan },
  meta: { fontSize: 12.5, color: Colors.secondaryText },
  desc: { fontSize: 13, color: Colors.secondaryText, marginTop: 4 },
});
