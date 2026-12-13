import React from 'react';
import { ActivityIndicator, Image, ImageStyle, StyleProp, Text, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';
import { colors, typography } from '../../theme/tokens';

/**
 * Protected image: fetched with the session token (React Native's <Image headers> is not
 * honoured on every platform/architecture) and rendered from an in-memory data URI.
 * Nothing is written to device storage.
 */
export function AuthImage({
  fileUrl,
  style,
  resizeMode = 'cover',
}: {
  fileUrl: string;
  style?: StyleProp<ImageStyle>;
  resizeMode?: 'cover' | 'contain';
}) {
  const query = useQuery({
    queryKey: ['auth-image', fileUrl],
    queryFn: () => api.fetchImageDataUri(fileUrl),
    staleTime: 10 * 60 * 1000,
    retry: 1,
  });

  if (query.data) {
    return <Image source={{ uri: query.data }} style={style} resizeMode={resizeMode} />;
  }
  return (
    <View style={[style as object, { alignItems: 'center', justifyContent: 'center' }]}>
      {query.isError ? (
        <Text style={{ ...typography.micro, color: colors.textMuted }}>Не удалось загрузить</Text>
      ) : (
        <ActivityIndicator color={colors.textMuted} />
      )}
    </View>
  );
}
