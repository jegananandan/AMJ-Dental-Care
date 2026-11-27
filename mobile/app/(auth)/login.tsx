import React, { useState } from 'react';
import {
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
import { AmjLogo } from '../../components/ui/AmjLogo';
import { Button } from '../../components/ui/Button';
import { getApiErrorMessage } from '../../utils/error';

export default function LoginScreen() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleContinue = async () => {
    setError('');
    const cleaned = email.trim().toLowerCase();
    if (!cleaned) {
      setError('Please enter your email address.');
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleaned)) {
      setError('Please enter a valid email address.');
      return;
    }

    setLoading(true);
    try {
      const res = await api.post('/auth/send-otp', {
        email: cleaned,
      });
      router.push({
        pathname: '/(auth)/otp',
        params: {
          userId: res.data.user_id,
          email: cleaned,
        },
      });
    } catch (err: any) {
      setError(getApiErrorMessage(err, 'Unable to send OTP.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <View style={styles.header}>
            <AmjLogo size={72} />
            <Text style={styles.heading}>Welcome to AMJ Dental Care</Text>
            <Text style={styles.subtext}>Enter your email address to continue.</Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.label}>Email Address</Text>
            <View style={[styles.inputRow, error ? styles.inputError : null]}>
              <TextInput
                style={styles.input}
                placeholder="you@example.com"
                placeholderTextColor={Colors.secondaryText}
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="email"
                value={email}
                onChangeText={(t) => {
                  setEmail(t);
                  if (error) setError('');
                }}
              />
            </View>
            {error ? <Text style={styles.errorText}>{error}</Text> : null}

            <Button
              title="Continue"
              onPress={handleContinue}
              loading={loading}
              style={{ marginTop: 20 }}
            />
          </View>

          <Text style={styles.footer}>
            We will send a 6-digit verification code to your email address.{'\n'}
            By continuing, you agree to our Clinic Terms & Privacy Policy.
          </Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.white },
  scroll: { flexGrow: 1, padding: 24, justifyContent: 'space-between' },
  header: { alignItems: 'center', marginTop: 32 },
  heading: {
    fontSize: 22,
    fontWeight: '800',
    color: Colors.text,
    marginTop: 18,
    textAlign: 'center',
  },
  subtext: {
    fontSize: 14,
    color: Colors.secondaryText,
    marginTop: 6,
    textAlign: 'center',
  },
  form: { marginTop: 28 },
  label: { fontSize: 13, fontWeight: '700', color: Colors.text, marginBottom: 8 },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    height: 52,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    paddingHorizontal: 14,
  },
  inputError: { borderColor: Colors.error },
  input: { flex: 1, fontSize: 16, color: Colors.text },
  errorText: { color: Colors.error, fontSize: 12.5, marginTop: 6, fontWeight: '500' },
  footer: {
    fontSize: 12,
    color: Colors.secondaryText,
    textAlign: 'center',
    lineHeight: 18,
    marginTop: 28,
  },
});
