import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ChevronLeft } from 'lucide-react-native';
import { BranchSelector } from '../../src/components/domain/BranchSelector';
import { LocalRecordsView, type RecordsTab } from '../../src/components/domain/LocalRecordsView';
import { ScreenContainer } from '../../src/components/ui/Feedback';
import { useBranchStore } from '../../src/store/useBranchStore';
import { colors, shadows, spacing, typography } from '../../src/theme/tokens';

export default function PatientRecordsScreen() {
  const router = useRouter();
  const { tab } = useLocalSearchParams<{ tab?: RecordsTab }>();
  const selectedBranch = useBranchStore((s) => s.selectedBranch);

  return (
    <ScreenContainer>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backCircle} accessibilityLabel="Назад">
          <ChevronLeft size={22} color={colors.textPrimary} />
        </Pressable>
        <Text style={styles.title}>Медицинские материалы</Text>
      </View>
      <BranchSelector compact />
      <LocalRecordsView
        key={selectedBranch?.id ?? 'none'}
        branchId={selectedBranch?.id}
        initialTab={tab === 'documents' || tab === 'media' ? tab : 'labs'}
      />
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
  title: { ...typography.h2, color: colors.textPrimary, flex: 1 },
});
