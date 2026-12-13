import React from 'react';
import { Tabs } from 'expo-router';
import { Calendar, ClipboardList, Home, User } from 'lucide-react-native';
import { colors, typography } from '../../../src/theme/tokens';

export default function PatientTabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: {
          backgroundColor: colors.surface,
          borderTopColor: colors.border,
          height: 68,
          paddingBottom: 10,
          paddingTop: 8,
        },
        tabBarLabelStyle: {
          ...typography.micro,
          fontSize: 11,
        },
      }}
    >
      <Tabs.Screen
        name="home"
        options={{
          title: 'Главная',
          tabBarIcon: ({ color, size }) => <Home size={size - 1} color={color} />,
        }}
      />
      <Tabs.Screen
        name="booking"
        options={{
          title: 'Запись',
          tabBarIcon: ({ color, size }) => <Calendar size={size - 1} color={color} />,
        }}
      />
      <Tabs.Screen
        name="history"
        options={{
          title: 'Медкарта',
          tabBarIcon: ({ color, size }) => <ClipboardList size={size - 1} color={color} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: 'Профиль',
          tabBarIcon: ({ color, size }) => <User size={size - 1} color={color} />,
        }}
      />
    </Tabs>
  );
}
