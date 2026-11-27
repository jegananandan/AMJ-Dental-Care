import React, { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../../services/api';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { useAuthStore } from '../../store/authStore';
import { getApiErrorMessage } from '../../utils/error';

function firstParam(val?: string | string[]): string {
  if (Array.isArray(val)) return val[0] || '';
  return val || '';
}

export default function OtpScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{
    userId: string;
    email: string;
  }>();

  const userId = firstParam(params.userId);
  const email = firstParam(params.email);

  const setTokensAndLoadUser = useAuthStore((s) => s.setTokensAndLoadUser);

  const [otp, setOtp] = useState('');
  const [countdown, setCountdown] = useState(60);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (countdown <= 0) return;
    const t = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [countdown]);

  const handleVerify = async () => {
    setError('');
    if (!userId) {
      setError('Missing verification session. Please go back and request a new OTP.');
      return;
    }
    if (otp.trim().length !== 6) {
      setError('Please enter the 6-digit OTP.');
      return;
    }
    setLoading(true);
    try {
      const res = await api.post('/auth/verify-otp', {
        user_id: userId,
        otp: otp.trim(),
      });
      await setTokensAndLoadUser(res.data.access_token, res.data.refresh_token);
      router.replace('/(tabs)');
    } catch (err: any) {
      setError(getApiErrorMessage(err, 'Incorrect OTP. Please try again.'));
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (countdown > 0) return;
    setError('');
    try {
      await api.post('/auth/send-otp', { email });
      setCountdown(60);
    } catch (err: any) {
      setError(getApiErrorMessage(err, 'Unable to resend OTP.'));
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1, padding: 24 }}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <TouchableOpacity style={styles.backBtn} onPress={() => router.back()}>
          <Ionicons name="arrow-back" size={22} color={Colors.primaryNavy} />
          <Text style={styles.backText}>Back</Text>
        </TouchableOpacity>

        <Text style={styles.heading}>Verify your email</Text>
        <Text style={styles.subtext}>
          Enter the 6-digit verification code sent to your email address: {email}
        </Text>

        <TextInput
          style={[styles.otpInput, error ? styles.otpInputError : null]}
          placeholder="000000"
          placeholderTextColor={Colors.secondaryText}
          keyboardType="number-pad"
          maxLength={6}
          value={otp}
          onChangeText={(t) => {
            setOtp(t.replace(/\D/g, ''));
            if (error) setError('');
          }}
        />
        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        <Button
          title="Verify & Continue"
          onPress={handleVerify}
          loading={loading}
          style={{ marginTop: 20 }}
        />

        <View style={styles.resendWrap}>
          {countdown > 0 ? (
            <Text style={styles.resendCountdown}>Resend OTP in {countdown}s</Text>
          ) : (
            <TouchableOpacity onPress={handleResend}>
              <Text style={styles.resendLink}>Resend OTP</Text>
            </TouchableOpacity>
          )}
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.white },
  backBtn: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 24 },
  backText: { color: Colors.primaryNavy, fontWeight: '600', fontSize: 15 },
  heading: { fontSize: 24, fontWeight: '800', color: Colors.text },
  subtext: { fontSize: 14, color: Colors.secondaryText, marginTop: 8, lineHeight: 20 },
  otpInput: {
    marginTop: 24,
    height: 56,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    textAlign: 'center',
    fontSize: 24,
    fontWeight: '800',
    letterSpacing: 10,
    color: Colors.text,
  },
  otpInputError: { borderColor: Colors.error },
  errorText: { color: Colors.error, fontSize: 13, marginTop: 8, textAlign: 'center' },
  resendWrap: { marginTop: 24, alignItems: 'center' },
  resendCountdown: { color: Colors.secondaryText, fontSize: 13.5 },
  resendLink: { color: Colors.brightCyan, fontSize: 14, fontWeight: '700' },
});
