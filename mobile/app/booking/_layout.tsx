import React from 'react';
import { Stack } from 'expo-router';
import { Colors } from '../../constants/colors';

export default function BookingLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: Colors.primaryNavy },
        headerTintColor: Colors.white,
        headerTitleStyle: { fontWeight: '700' },
      }}
    >
      <Stack.Screen name="service" options={{ title: 'Step 1 of 5: Select Service' }} />
      <Stack.Screen name="date" options={{ title: 'Step 2 of 5: Select Date' }} />
      <Stack.Screen name="time" options={{ title: 'Step 3 of 5: Select Time Slot' }} />
      <Stack.Screen name="details" options={{ title: 'Step 4 of 5: Patient Notes' }} />
      <Stack.Screen name="review" options={{ title: 'Step 5 of 5: Review & Submit' }} />
      <Stack.Screen name="confirmation" options={{ title: 'Booking Submitted', headerBackVisible: false }} />
    </Stack>
  );
}
