import React from 'react';
import { Stack } from 'expo-router';
import { RoleGate } from '../../src/components/domain/RoleGate';
import { colors } from '../../src/theme/tokens';

export default function DoctorLayout() {
  return (
    <RoleGate role="doctor">
      <Stack
        screenOptions={{
          headerShown: false,
          contentStyle: { backgroundColor: colors.background },
        }}
      />
    </RoleGate>
  );
}
