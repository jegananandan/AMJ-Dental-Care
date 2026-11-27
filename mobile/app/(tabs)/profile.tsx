import React, { useEffect, useState } from 'react';
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { useAuthStore } from '../../store/authStore';

export default function ProfileScreen() {
  const router = useRouter();
  const { user, refreshUser, logout } = useAuthStore();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [gender, setGender] = useState('');
  const [address, setAddress] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user?.profile) {
      setFullName(user.profile.full_name || '');
      setEmail(user.profile.email || '');
      setGender(user.profile.gender || '');
      setAddress(user.profile.address || '');
    }
  }, [user]);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put('/patients/profile', {
        full_name: fullName.trim() || null,
        email: email.trim() || null,
        gender: gender.trim() || null,
        address: address.trim() || null,
      });
      await refreshUser();
      Alert.alert('Success', 'Your profile has been updated.');
    } catch {
      Alert.alert('Error', 'Could not update profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    router.replace('/(auth)/login');
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={styles.scroll}>
          <Text style={styles.title}>My Profile</Text>

          <Card style={styles.topCard}>
            <View style={styles.avatar}>
              <Text style={styles.avatarText}>
                {(fullName || 'P').charAt(0).toUpperCase()}
              </Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.name}>{fullName || 'AMJ Patient'}</Text>
              <Text style={styles.mobile}>
                {user?.profile?.email || `${user?.country_code || ''} ${user?.mobile_number || ''}`.trim()} · Verified
              </Text>
            </View>
          </Card>

          <Card style={{ gap: 12 }}>
            <View>
              <Text style={styles.label}>Full Name</Text>
              <TextInput
                style={styles.input}
                value={fullName}
                onChangeText={setFullName}
                placeholder="Enter your name"
              />
            </View>
            <View>
              <Text style={styles.label}>Email (Optional)</Text>
              <TextInput
                style={styles.input}
                value={email}
                onChangeText={setEmail}
                keyboardType="email-address"
                placeholder="you@example.com"
              />
            </View>
            <View>
              <Text style={styles.label}>Gender (Optional)</Text>
              <TextInput
                style={styles.input}
                value={gender}
                onChangeText={setGender}
                placeholder="Male / Female / Other"
              />
            </View>
            <View>
              <Text style={styles.label}>Address (Optional)</Text>
              <TextInput
                style={[styles.input, { height: 72, textAlignVertical: 'top', paddingTop: 10 }]}
                value={address}
                onChangeText={setAddress}
                multiline
                placeholder="Your address"
              />
            </View>

            <Button title="Save Profile" onPress={handleSave} loading={saving} />
          </Card>

          <Button
            title="Clinic Information"
            variant="secondary"
            onPress={() => router.push('/clinic')}
          />

          <Button title="Logout" variant="danger" onPress={handleLogout} />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.background },
  scroll: { padding: 16, gap: 14, paddingBottom: 32 },
  title: { fontSize: 22, fontWeight: '800', color: Colors.text },
  topCard: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  avatar: {
    width: 52,
    height: 52,
    borderRadius: 26,
    backgroundColor: Colors.primaryNavy,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: { color: Colors.white, fontSize: 20, fontWeight: '800' },
  name: { fontSize: 17, fontWeight: '700', color: Colors.text },
  mobile: { fontSize: 13, color: Colors.success, fontWeight: '600', marginTop: 2 },
  label: { fontSize: 13, fontWeight: '700', color: Colors.text, marginBottom: 6 },
  input: {
    height: 48,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    paddingHorizontal: 12,
    fontSize: 14.5,
    color: Colors.text,
  },
});
