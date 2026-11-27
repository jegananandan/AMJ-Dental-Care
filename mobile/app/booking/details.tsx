import React, { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
  Modal,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Calendar } from 'react-native-calendars';
import { Ionicons } from '@expo/vector-icons';
import { Colors } from '../../constants/colors';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { useAuthStore } from '../../store/authStore';
import { useBookingStore } from '../../store/bookingStore';

const GENDER_OPTIONS = ['Male', 'Female', 'Other', 'Prefer not to say'] as const;

export function calculateAgeFromDob(dobStr: string): number | null {
  if (!dobStr || !/^\d{4}-\d{2}-\d{2}$/.test(dobStr)) return null;
  const [y, m, d] = dobStr.split('-').map(Number);
  const today = new Date();
  let age = today.getFullYear() - y;
  const monthDiff = today.getMonth() + 1 - m;
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < d)) {
    age -= 1;
  }
  return age >= 0 && age <= 120 ? age : null;
}

export default function BookingDetailsScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const {
    patientFullName,
    patientDob,
    patientGender,
    patientMobile,
    patientNotes,
    setPatientDetails,
  } = useBookingStore();

  const [fullName, setFullName] = useState(patientFullName || user?.profile?.full_name || '');
  const [dob, setDob] = useState(patientDob || user?.profile?.dob || '');
  const [gender, setGender] = useState(patientGender || user?.profile?.gender || '');
  const [mobile, setMobile] = useState(patientMobile || user?.mobile_number || '');
  const [notes, setNotes] = useState(patientNotes || '');
  const [errors, setErrors] = useState<Record<string, string>>({});

  const [pickerVisible, setPickerVisible] = useState(false);
  const [calendarYear, setCalendarYear] = useState(() => {
    const initial = patientDob || user?.profile?.dob;
    return initial ? parseInt(initial.slice(0, 4), 10) : 1995;
  });

  const calculatedAge = calculateAgeFromDob(dob);
  const todayStr = new Date().toISOString().slice(0, 10);

  // Sync store whenever user navigates back/forward
  useEffect(() => {
    setPatientDetails({
      fullName,
      dob,
      age: calculateAgeFromDob(dob),
      gender,
      mobile,
      notes,
    });
  }, [fullName, dob, gender, mobile, notes, setPatientDetails]);

  const validateAndContinue = () => {
    const nextErrors: Record<string, string> = {};
    const trimmedName = fullName.trim();
    const cleanedMobile = mobile.replace(/[\s\-]/g, '');

    if (!trimmedName || trimmedName.length < 2) {
      nextErrors.fullName = 'Please enter your full name.';
    }
    if (!dob || calculateAgeFromDob(dob) === null) {
      nextErrors.dob = 'Please select your date of birth.';
    }
    if (!gender) {
      nextErrors.gender = 'Please select your gender.';
    }
    if (!cleanedMobile || !/^\d{10,15}$/.test(cleanedMobile)) {
      nextErrors.mobile = 'Please enter a valid 10-digit mobile number.';
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    setPatientDetails({
      fullName: trimmedName,
      dob,
      age: calculateAgeFromDob(dob),
      gender,
      mobile: cleanedMobile,
      notes: notes.trim(),
    });
    router.push('/booking/review');
  };

  const currentYear = new Date().getFullYear();
  const calendarMonthStr = `${calendarYear}-${dob ? dob.slice(5, 7) : '01'}-01`;

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <Card style={{ gap: 14 }}>
          <Text style={styles.sectionHeading}>Patient Information</Text>

          {/* Full Name */}
          <View>
            <Text style={styles.label}>Full Name *</Text>
            <TextInput
              style={[styles.input, errors.fullName ? styles.inputError : null]}
              placeholder="Enter patient full name"
              placeholderTextColor={Colors.secondaryText}
              value={fullName}
              onChangeText={(t) => {
                setFullName(t);
                if (errors.fullName) setErrors((e) => ({ ...e, fullName: '' }));
              }}
            />
            {errors.fullName ? <Text style={styles.errorText}>{errors.fullName}</Text> : null}
          </View>

          {/* Date of Birth & Calculated Age */}
          <View style={styles.rowGap}>
            <View style={{ flex: 2 }}>
              <Text style={styles.label}>Date of Birth *</Text>
              <TouchableOpacity
                style={[styles.pickerBtn, errors.dob ? styles.inputError : null]}
                onPress={() => setPickerVisible(true)}
              >
                <Ionicons name="calendar-outline" size={18} color={Colors.primaryNavy} />
                <Text style={dob ? styles.pickerText : styles.pickerPlaceholder}>
                  {dob || 'Select DOB'}
                </Text>
              </TouchableOpacity>
              {errors.dob ? <Text style={styles.errorText}>{errors.dob}</Text> : null}
            </View>

            <View style={{ flex: 1 }}>
              <Text style={styles.label}>Age</Text>
              <View style={styles.ageBox}>
                <Text style={styles.ageText}>
                  {calculatedAge !== null ? `${calculatedAge} yrs` : '—'}
                </Text>
              </View>
            </View>
          </View>

          {/* Gender */}
          <View>
            <Text style={styles.label}>Gender *</Text>
            <View style={styles.genderGrid}>
              {GENDER_OPTIONS.map((opt) => {
                const active = gender === opt;
                return (
                  <TouchableOpacity
                    key={opt}
                    style={[styles.genderBtn, active && styles.genderBtnActive]}
                    onPress={() => {
                      setGender(opt);
                      if (errors.gender) setErrors((e) => ({ ...e, gender: '' }));
                    }}
                  >
                    <Text style={[styles.genderText, active && styles.genderTextActive]}>
                      {opt}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
            {errors.gender ? <Text style={styles.errorText}>{errors.gender}</Text> : null}
          </View>

          {/* Mobile Number */}
          <View>
            <Text style={styles.label}>Mobile Number *</Text>
            <TextInput
              style={[styles.input, errors.mobile ? styles.inputError : null]}
              placeholder="10-digit mobile number"
              placeholderTextColor={Colors.secondaryText}
              keyboardType="phone-pad"
              maxLength={15}
              value={mobile}
              onChangeText={(t) => {
                setMobile(t);
                if (errors.mobile) setErrors((e) => ({ ...e, mobile: '' }));
              }}
            />
            {errors.mobile ? <Text style={styles.errorText}>{errors.mobile}</Text> : null}
          </View>

          {/* Symptoms / Reason for Visit */}
          <View>
            <Text style={styles.label}>Symptoms / Reason for Visit (Optional)</Text>
            <TextInput
              style={styles.textarea}
              multiline
              numberOfLines={4}
              placeholder="Describe any tooth pain, sensitivity, or special request..."
              placeholderTextColor={Colors.secondaryText}
              value={notes}
              onChangeText={setNotes}
            />
          </View>
        </Card>

        <Button
          title="Review Appointment"
          onPress={validateAndContinue}
          style={{ marginTop: 18 }}
        />
      </ScrollView>

      {/* DOB Calendar Picker Modal */}
      <Modal
        visible={pickerVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setPickerVisible(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalBox}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Select Date of Birth</Text>
              <TouchableOpacity onPress={() => setPickerVisible(false)}>
                <Ionicons name="close" size={22} color={Colors.text} />
              </TouchableOpacity>
            </View>

            {/* Quick Year Stepper */}
            <View style={styles.yearRow}>
              <TouchableOpacity
                style={styles.yearBtn}
                onPress={() => setCalendarYear((y) => Math.max(1920, y - 5))}
              >
                <Text style={styles.yearBtnText}>-5 yrs</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={styles.yearBtn}
                onPress={() => setCalendarYear((y) => Math.max(1920, y - 1))}
              >
                <Text style={styles.yearBtnText}>-1 yr</Text>
              </TouchableOpacity>
              <Text style={styles.yearLabel}>{calendarYear}</Text>
              <TouchableOpacity
                style={styles.yearBtn}
                onPress={() => setCalendarYear((y) => Math.min(currentYear, y + 1))}
              >
                <Text style={styles.yearBtnText}>+1 yr</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={styles.yearBtn}
                onPress={() => setCalendarYear((y) => Math.min(currentYear, y + 5))}
              >
                <Text style={styles.yearBtnText}>+5 yrs</Text>
              </TouchableOpacity>
            </View>

            <Calendar
              key={calendarYear}
              current={calendarMonthStr}
              maxDate={todayStr}
              markedDates={dob ? { [dob]: { selected: true, selectedColor: Colors.primaryNavy } } : {}}
              onDayPress={(day) => {
                setDob(day.dateString);
                if (errors.dob) setErrors((e) => ({ ...e, dob: '' }));
                setPickerVisible(false);
              }}
              theme={{
                todayTextColor: Colors.brightCyan,
                arrowColor: Colors.primaryNavy,
                selectedDayBackgroundColor: Colors.primaryNavy,
              }}
            />
          </View>
        </View>
      </Modal>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.background },
  scroll: { padding: 16, paddingBottom: 32 },
  sectionHeading: { fontSize: 16.5, fontWeight: '800', color: Colors.text },
  label: { fontSize: 13, fontWeight: '700', color: Colors.text, marginBottom: 6 },
  input: {
    height: 48,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    paddingHorizontal: 12,
    fontSize: 14.5,
    color: Colors.text,
  },
  inputError: { borderColor: Colors.error },
  errorText: { color: Colors.error, fontSize: 12, marginTop: 4, fontWeight: '500' },
  rowGap: { flexDirection: 'row', gap: 10 },
  pickerBtn: {
    height: 48,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    paddingHorizontal: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  pickerText: { fontSize: 14.5, color: Colors.text, fontWeight: '600' },
  pickerPlaceholder: { fontSize: 14.5, color: Colors.secondaryText },
  ageBox: {
    height: 48,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: '#EEF4FB',
    alignItems: 'center',
    justifyContent: 'center',
  },
  ageText: { fontSize: 14.5, fontWeight: '800', color: Colors.primaryNavy },
  genderGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  genderBtn: {
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
  },
  genderBtnActive: {
    borderColor: Colors.primaryNavy,
    backgroundColor: '#EAF1FC',
  },
  genderText: { fontSize: 13, fontWeight: '600', color: Colors.secondaryText },
  genderTextActive: { color: Colors.primaryNavy, fontWeight: '700' },
  textarea: {
    minHeight: 96,
    borderRadius: 8,
    borderWidth: 1.5,
    borderColor: Colors.border,
    backgroundColor: Colors.inputBg,
    padding: 12,
    textAlignVertical: 'top',
    fontSize: 14,
    color: Colors.text,
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(8, 44, 104, 0.5)',
    justifyContent: 'center',
    padding: 18,
  },
  modalBox: {
    backgroundColor: Colors.white,
    borderRadius: 14,
    padding: 16,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  modalTitle: { fontSize: 16, fontWeight: '800', color: Colors.text },
  yearRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
    gap: 6,
  },
  yearBtn: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 6,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  yearBtnText: { fontSize: 12, fontWeight: '700', color: Colors.primaryNavy },
  yearLabel: { fontSize: 15, fontWeight: '800', color: Colors.text },
});
