import React from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Calendar, Check, ChevronRight, Clock, Star, Stethoscope } from 'lucide-react-native';
import { colors, radii, shadows, spacing, typography } from '../../theme/tokens';
import type {
  AvailabilitySlot,
  BookingServiceItem,
  BookingStaffMember,
  JournalItem,
} from '../../types/api';
import {
  formatDateRu,
  formatDurationMinutes,
  formatKzt,
  formatPriceRange,
  formatShortDateParts,
  statusColorKey,
} from '../../utils/formatters';
import { Badge, StatusPill } from '../ui/Badge';
import { Card } from '../ui/Card';
import { Avatar } from '../ui/Feedback';

export function ServiceCard({
  service,
  onPress,
}: {
  service: BookingServiceItem;
  onPress: () => void;
}) {
  return (
    <Card onPress={onPress} style={styles.serviceCard}>
      <View style={styles.rowBetween}>
        <View style={styles.serviceIconWrap}>
          <Stethoscope size={20} color={colors.lavender} />
        </View>
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={styles.cardTitle}>{service.name}</Text>
          <View style={styles.metaRow}>
            <Clock size={13} color={colors.textSecondary} />
            <Text style={styles.metaText}>{formatDurationMinutes(service.duration)}</Text>
            {service.slots_count > 0 ? (
              <Text style={styles.metaText}>· {service.slots_count} окон</Text>
            ) : null}
          </View>
        </View>
        <View style={styles.priceCol}>
          <Text style={styles.priceText}>
            {formatPriceRange(service.minCost, service.maxCost, service.cost)}
          </Text>
          <ChevronRight size={18} color={colors.textMuted} />
        </View>
      </View>
    </Card>
  );
}

export function DoctorCard({
  doctor,
  onPress,
  selected = false,
  index = 0,
}: {
  doctor: BookingStaffMember;
  onPress: () => void;
  selected?: boolean;
  index?: number;
}) {
  const tone = index % 2 === 0 ? 'mint' : 'blush';
  return (
    <Card
      onPress={onPress}
      style={[styles.doctorCard, selected && styles.doctorCardSelected]}
    >
      <View style={styles.doctorRow}>
        <Avatar name={doctor.fullname} size={52} tone={tone} />
        <View style={{ flex: 1, gap: 3 }}>
          <Text style={styles.cardTitle}>{doctor.fullname}</Text>
          <Text style={styles.metaText} numberOfLines={2}>
            {doctor.position || 'Специалист клиники'}
          </Text>
          <View style={styles.metaRow}>
            {doctor.rating != null && Number(doctor.rating) > 0 ? (
              <View style={styles.ratingRow}>
                <Star size={13} color={colors.textPrimary} fill={colors.textPrimary} />
                <Text style={styles.ratingText}>
                  {doctor.rating}
                  {doctor.reviews_count > 0 ? ` · ${doctor.reviews_count} отзывов` : ''}
                </Text>
              </View>
            ) : null}
            {doctor.duration ? (
              <Text style={styles.metaText}>{formatDurationMinutes(doctor.duration)}</Text>
            ) : null}
            {doctor.cost != null ? (
              <Text style={styles.priceInline}>{formatKzt(doctor.cost)}</Text>
            ) : null}
          </View>
        </View>
        {selected ? (
          <View style={styles.selectedCheck}>
            <Check size={15} color={colors.textOnPrimary} />
          </View>
        ) : (
          <ChevronRight size={18} color={colors.textMuted} />
        )}
      </View>
    </Card>
  );
}

export function AppointmentCard({
  item,
  onPress,
  showPatientId = false,
}: {
  item: JournalItem;
  onPress?: () => void;
  showPatientId?: boolean;
}) {
  const firstService =
    item.details?.[0]?.service_name ||
    (item.details?.[0] ? `Услуга #${item.details[0].service_id}` : 'Консультация');
  const totalCost = (item.details ?? []).reduce((sum, d) => sum + Number(d.cost || 0), 0);

  return (
    <Card onPress={onPress}>
      <View style={styles.rowBetween}>
        <View style={styles.metaRow}>
          <Calendar size={14} color={colors.primary} />
          <Text style={styles.dateHeading}>{formatDateRu(item.day)}</Text>
        </View>
        <StatusPill label={item.status_label} tone={statusColorKey(item.status)} />
      </View>

      <View style={styles.apptBody}>
        <Text style={styles.cardTitle}>{firstService}</Text>
        <View style={styles.metaRow}>
          <Clock size={14} color={colors.textSecondary} />
          <Text style={styles.metaText}>
            {item.time_from || '--:--'}
            {item.time_to ? ` – ${item.time_to}` : ''}
          </Text>
          <Stethoscope size={14} color={colors.textSecondary} style={{ marginLeft: 8 }} />
          <Text style={styles.metaText} numberOfLines={1}>
            {item.doctor_name || `Врач #${item.master_id}`}
          </Text>
        </View>
        {showPatientId ? (
          <Text style={styles.metaText}>Пациент ID: #{item.patient_id}</Text>
        ) : null}
      </View>

      <View style={styles.apptFooter}>
        <Badge label={`В МИС MyDoc · №${item.id}`} tone="mint" />
        {totalCost > 0 ? <Text style={styles.priceInline}>{formatKzt(totalCost)}</Text> : null}
      </View>
    </Card>
  );
}

export function DateSelector({
  dates,
  selectedDate,
  onSelect,
}: {
  dates: string[];
  selectedDate: string | null;
  onSelect: (date: string) => void;
}) {
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={styles.dateList}
    >
      {dates.map((iso) => {
        const active = selectedDate === iso;
        const { weekday, day } = formatShortDateParts(iso);
        return (
          <Pressable
            key={iso}
            onPress={() => onSelect(iso)}
            style={[styles.dateChip, active && styles.dateChipActive]}
          >
            <Text style={[styles.dateWd, active && styles.dateTextActive]}>{weekday}</Text>
            <Text style={[styles.dateDay, active && styles.dateTextActive]}>{day}</Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

export function TimeSlotSelector({
  slots,
  selectedSlot,
  onSelect,
}: {
  slots: AvailabilitySlot[];
  selectedSlot: AvailabilitySlot | null;
  onSelect: (slot: AvailabilitySlot) => void;
}) {
  return (
    <View style={styles.slotGrid}>
      {slots.map((slot) => {
        const active = selectedSlot?.from_time === slot.from_time;
        return (
          <Pressable
            key={`${slot.from}-${slot.to}`}
            onPress={() => onSelect(slot)}
            style={[styles.slotChip, active && styles.slotChipActive]}
          >
            <Text style={[styles.slotText, active && styles.slotTextActive]}>
              {slot.from_time}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  serviceCard: {
    paddingVertical: spacing.md,
  },
  serviceIconWrap: {
    width: 44,
    height: 44,
    borderRadius: 14,
    backgroundColor: colors.lavenderLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  cardTitle: {
    ...typography.h3,
    color: colors.textPrimary,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 6,
  },
  metaText: {
    ...typography.caption,
    color: colors.textSecondary,
  },
  priceCol: {
    alignItems: 'flex-end',
    gap: 4,
  },
  priceText: {
    ...typography.bodyMedium,
    color: colors.primary,
  },
  priceInline: {
    ...typography.captionMedium,
    color: colors.primary,
  },
  doctorCard: {
    borderWidth: 1.5,
    borderColor: 'transparent',
  },
  doctorCardSelected: {
    borderColor: colors.primary,
  },
  doctorRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  ratingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  ratingText: {
    ...typography.captionMedium,
    color: colors.textPrimary,
  },
  selectedCheck: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dateHeading: {
    ...typography.captionMedium,
    color: colors.primary,
  },
  apptBody: {
    marginTop: spacing.sm,
    gap: 6,
  },
  apptFooter: {
    marginTop: spacing.sm,
    paddingTop: spacing.sm,
    borderTopWidth: 1,
    borderTopColor: colors.border,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  dateList: {
    gap: spacing.xs + 2,
    paddingVertical: 4,
  },
  dateChip: {
    width: 64,
    paddingVertical: spacing.sm + 2,
    borderRadius: radii.lg,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    gap: 4,
    ...shadows.subtle,
  },
  dateChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  dateWd: {
    ...typography.micro,
    color: colors.textSecondary,
    textTransform: 'lowercase',
  },
  dateDay: {
    ...typography.h2,
    color: colors.textPrimary,
  },
  dateTextActive: {
    color: colors.textOnPrimary,
  },
  slotGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs + 2,
  },
  slotChip: {
    minWidth: 78,
    minHeight: 44,
    paddingHorizontal: spacing.md,
    borderRadius: radii.md,
    borderWidth: 1,
    borderColor: '#C9DFD9',
    backgroundColor: '#F3FAF7',
    alignItems: 'center',
    justifyContent: 'center',
  },
  slotChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
  },
  slotText: {
    ...typography.bodyMedium,
    color: colors.mint,
  },
  slotTextActive: {
    color: colors.textOnPrimary,
  },
});
