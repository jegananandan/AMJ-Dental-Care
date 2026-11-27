import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Stack, useRouter } from 'expo-router';
import * as Linking from 'expo-linking';
import { Ionicons } from '@expo/vector-icons';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { ClinicSettings } from '../../types';
import { AmjLogo } from '../../components/ui/AmjLogo';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { LoadingView } from '../../components/ui/ScreenState';

const DEFAULT_DOCTOR = 'Dr. Jayasree';
const DEFAULT_PHONE = '9080096453';
const DEFAULT_EMAIL = 'amjdentalcare@gmail.com';

export default function ClinicInfoScreen() {
  const router = useRouter();
  const [info, setInfo] = useState<ClinicSettings | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<ClinicSettings>('/settings/clinic')
      .then((res) => setInfo(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingView />;

  const phone =
    info?.phone && !info.phone.startsWith('Configure') ? info.phone : DEFAULT_PHONE;
  const email =
    info?.email && !info.email.startsWith('Configure') ? info.email : DEFAULT_EMAIL;
  const whatsapp =
    info?.whatsapp_number && !info.whatsapp_number.startsWith('Configure')
      ? info.whatsapp_number
      : `91${DEFAULT_PHONE}`;

  return (
    <View style={{ flex: 1, backgroundColor: Colors.background }}>
      <Stack.Screen
        options={{
          headerShown: true,
          title: 'Contact & Clinic Info',
          headerStyle: { backgroundColor: Colors.primaryNavy },
          headerTintColor: Colors.white,
        }}
      />
      <ScrollView contentContainerStyle={{ padding: 16, gap: 14 }}>
        <Card style={{ alignItems: 'center', gap: 8 }}>
          <AmjLogo size={64} />
          <Text style={styles.title}>{info?.clinic_name || 'AMJ Dental Care'}</Text>
          <Text style={styles.sub}>Your Smile, Our Priority</Text>
        </Card>

        <Card style={{ gap: 10 }}>
          <Text style={styles.section}>Doctor & Contact Details</Text>
          <View style={styles.row}>
            <Ionicons name="person-outline" size={18} color={Colors.primaryNavy} />
            <Text style={styles.meta}>Doctor: {DEFAULT_DOCTOR}</Text>
          </View>

          <TouchableOpacity
            style={styles.row}
            onPress={() => Linking.openURL(`tel:${phone}`)}
          >
            <Ionicons name="call-outline" size={18} color={Colors.primaryNavy} />
            <Text style={styles.linkText}>Phone: {phone}</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={styles.row}
            onPress={() => Linking.openURL(`mailto:${email}`)}
          >
            <Ionicons name="mail-outline" size={18} color={Colors.primaryNavy} />
            <Text style={styles.linkText}>Email: {email}</Text>
          </TouchableOpacity>

          {info?.address && !info.address.startsWith('Configure') ? (
            <View style={styles.row}>
              <Ionicons name="location-outline" size={18} color={Colors.primaryNavy} />
              <Text style={styles.meta}>{info.address}</Text>
            </View>
          ) : null}
        </Card>

        <Card style={{ gap: 6 }}>
          <Text style={styles.section}>Working Hours (Mon – Sun, IST)</Text>
          <Text style={styles.meta}>Morning: 9:00 AM – 12:00 PM</Text>
          <Text style={styles.meta}>Evening: 4:00 PM – 9:00 PM</Text>
        </Card>

        <View style={{ gap: 10 }}>
          <Button title={`Call ${phone}`} onPress={() => Linking.openURL(`tel:${phone}`)} />
          <Button
            title="Email Clinic"
            variant="secondary"
            onPress={() => Linking.openURL(`mailto:${email}`)}
          />
          <Button
            title="WhatsApp Clinic"
            variant="outline"
            onPress={() => Linking.openURL(`https://wa.me/${whatsapp.replace(/\D/g, '')}`)}
          />
          {info?.google_maps_url ? (
            <Button
              title="Open Maps"
              variant="outline"
              onPress={() => Linking.openURL(info.google_maps_url!)}
            />
          ) : null}
          <Button title="Book Appointment" onPress={() => router.push('/booking/service')} />
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  title: { fontSize: 20, fontWeight: '800', color: Colors.text },
  sub: { fontSize: 13, color: Colors.brightCyan, fontWeight: '600' },
  section: { fontSize: 15, fontWeight: '700', color: Colors.primaryNavy, marginBottom: 2 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 2 },
  meta: { fontSize: 14, color: Colors.text, flex: 1 },
  linkText: {
    fontSize: 14,
    color: Colors.primaryNavy,
    fontWeight: '700',
    textDecorationLine: 'underline',
    flex: 1,
  },
});
