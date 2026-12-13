import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ChevronLeft } from 'lucide-react-native';
import { LocalRecordsView, type RecordsTab } from '../../src/components/domain/LocalRecordsView';
import { EmptyState, ScreenContainer } from '../../src/components/ui/Feedback';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, shadows, spacing, typography } from '../../src/theme/tokens';

export default function DoctorPatientRecordsScreen() {
  const router = useRouter();
  const { patientId, patientName, tab } = useLocalSearchParams<{
    patientId?: string;
    patientName?: string;
    tab?: RecordsTab;
  }>();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);
  const pid = patientId ? Number(patientId) : null;

  return (
    <ScreenContainer>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
          <ChevronLeft size={22} color={colors.textPrimary} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Результаты и документы</Text>
          <Text style={styles.sub} numberOfLines={1}>
            {patientName || 'Пациент'} · {selectedBranch?.name ?? 'филиал не выбран'}
          </Text>
        </View>
      </View>
      {pid ? (
        <LocalRecordsView branchId={selectedBranch?.id} patientId={pid} initialTab={tab ?? 'labs'} />
      ) : (
        <EmptyState title="Пациент не выбран" description="Откройте карточку пациента из расписания или поиска." />
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  topBar: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  backCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    ...shadows.subtle,
  },
  title: { ...typography.h2, color: colors.textPrimary },
  sub: { ...typography.caption, color: colors.textSecondary },
});
