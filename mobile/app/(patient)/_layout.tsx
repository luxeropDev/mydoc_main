import React from 'react';
import { Stack } from 'expo-router';
import { RoleGate } from '../../src/components/domain/RoleGate';
import { colors } from '../../src/theme/tokens';

export default function PatientLayout() {
  return (
    <RoleGate role="patient">
      <Stack
        screenOptions={{
          headerShown: false,
          contentStyle: { backgroundColor: colors.background },
        }}
      />
    </RoleGate>
  );
}
