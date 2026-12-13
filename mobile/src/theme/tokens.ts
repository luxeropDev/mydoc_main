/**
 * Design Tokens: «Тёплая премиальная клиника»
 * Source: MyDoc — дизайн приложения в стиле клиники.pdf (Page 7)
 */

export const colors = {
  // Brand & Mode Accents
  primary: '#B0174F',       // Малиновый — главные пациентские CTA и акценты
  primaryDark: '#8E103E',   // Тёмно-малиновый для контрастного текста/pressed
  primaryLight: '#FCE8EF',  // Дополнительный розовый (бейджи, мягкие акценты)
  primarySoft: '#FDF1F5',   // Очень мягкий розовый

  mint: '#2F5D57',          // Глубокая мята — режим врача, статусы «ок»
  mintDark: '#234742',      // Тёмная мята
  mintLight: '#E3F0EC',     // Светлая мята

  lavender: '#5B3E96',      // Лаванда — Smart Visit, подсказки
  lavenderDark: '#472E7A',  // Тёмная лаванда
  lavenderLight: '#EDE6F7', // Светлая лаванда

  peach: '#FFF0E3',         // Тёплый дополнительный оттенок (черновики, оплаты)
  peachText: '#9A5B1F',     // Контрастный тёплый текст

  // Surfaces & Backgrounds
  background: '#FFF7F9',    // Основной фон
  surface: '#FFFFFF',       // Карточки и инпуты
  surfaceMuted: '#F9EEF2',  // Вторичная тёплая поверхность
  surfaceSubtle: '#FDF5F7', // Мягкий фон при нажатии

  // Typography
  textPrimary: '#2B1B24',   // Основной текст (WCAG AA+)
  textSecondary: '#6E5A65', // Вторичный текст (WCAG AA)
  textMuted: '#8D7A84',     // Плейсхолдеры и подписи
  textOnPrimary: '#FFFFFF', // Белый текст на малиновом / мятном / лавандовом

  // Dividers & Borders (subtle, warm)
  border: '#F1E2E8',
  borderStrong: '#E2CCD5',

  // Semantic Statuses
  success: '#2F5D57',
  successBg: '#E3F0EC',
  warning: '#9A5B1F',
  warningBg: '#FFF0E3',
  danger: '#B42348',
  dangerBg: '#FCE8EF',
  info: '#5B3E96',
  infoBg: '#EDE6F7',
} as const;

export const fonts = {
  display: 'PlayfairDisplay_700Bold',
  displaySemi: 'PlayfairDisplay_600SemiBold',
  sans: 'Manrope_400Regular',
  sansMedium: 'Manrope_500Medium',
  sansSemi: 'Manrope_600SemiBold',
  sansBold: 'Manrope_700Bold',
} as const;

export const spacing = {
  xxs: 4,
  xs: 8,
  sm: 12,
  md: 16,
  lg: 20,
  xl: 24,
  xxl: 32,
} as const;

export const radii = {
  sm: 12,
  md: 16,
  lg: 20,
  xl: 24,
  full: 999,
} as const;

export const typography = {
  displayHero: {
    fontFamily: fonts.display,
    fontSize: 32,
    lineHeight: 38,
    letterSpacing: -0.3,
  },
  display: {
    fontFamily: fonts.display,
    fontSize: 26,
    lineHeight: 32,
    letterSpacing: -0.2,
  },
  hero: {
    fontFamily: fonts.display,
    fontSize: 26,
    lineHeight: 32,
    letterSpacing: -0.2,
  },
  h1: {
    fontFamily: fonts.sansBold,
    fontSize: 22,
    lineHeight: 28,
    letterSpacing: -0.2,
  },
  h2: {
    fontFamily: fonts.sansBold,
    fontSize: 18,
    lineHeight: 24,
    letterSpacing: -0.1,
  },
  h3: {
    fontFamily: fonts.sansSemi,
    fontSize: 16,
    lineHeight: 22,
  },
  body: {
    fontFamily: fonts.sans,
    fontSize: 15,
    lineHeight: 22,
  },
  bodyMedium: {
    fontFamily: fonts.sansSemi,
    fontSize: 15,
    lineHeight: 22,
  },
  caption: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 18,
  },
  captionMedium: {
    fontFamily: fonts.sansSemi,
    fontSize: 13,
    lineHeight: 18,
  },
  micro: {
    fontFamily: fonts.sansSemi,
    fontSize: 11,
    lineHeight: 15,
    letterSpacing: 0.2,
  },
} as const;

export const shadows = {
  card: {
    shadowColor: '#2B1B24',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.06,
    shadowRadius: 16,
    elevation: 3,
  },
  subtle: {
    shadowColor: '#2B1B24',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.04,
    shadowRadius: 8,
    elevation: 1,
  },
  floating: {
    shadowColor: '#B0174F',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.14,
    shadowRadius: 18,
    elevation: 5,
  },
} as const;
