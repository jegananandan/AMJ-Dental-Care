import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Specialist } from '../../types';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorView, LoadingView } from '../../components/ui/ScreenState';
import { useBookingStore } from '../../store/bookingStore';

export default function SpecialistDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const setSpecialist = useBookingStore((s) => s.setSpecialist);
  const [spec, setSpec] = useState<Specialist | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Specialist>(`/specialists/${id}`)
      .then((res) => setSpec(res.data))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <LoadingView />;
  if (!spec) return <ErrorView message="Specialist not found" />;

  return (
    <View style={{ flex: 1, backgroundColor: Colors.background }}>
      <Stack.Screen
        options={{
          headerShown: true,
          title: spec.full_name,
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
        }}
      />
      <ScrollView contentContainerStyle={{ padding: 16, gap: 14 }}>
        <Card style={{ gap: 8 }}>
          <Text style={styles.name}>{spec.full_name}</Text>
          <Text style={styles.spec}>{spec.specialty}</Text>
          <Text style={styles.meta}>{spec.experience_years} years experience</Text>
          {spec.description ? <Text style={styles.desc}>{spec.description}</Text> : null}
        </Card>

        <Button
          title="Book with this Specialist"
          onPress={() => {
            setSpecialist(spec);
            router.push('/booking/service');
          }}
        />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  name: { fontSize: 19, fontWeight: '800', color: Colors.text },
  spec: { fontSize: 15, fontWeight: '700', color: Colors.brightCyan },
  meta: { fontSize: 13.5, color: Colors.secondaryText },
  desc: { fontSize: 14, color: Colors.text, lineHeight: 20, marginTop: 6 },
});
