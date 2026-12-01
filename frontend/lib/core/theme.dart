import 'package:material_ui/material_ui.dart';

class WellnessTheme {
  static const Color primaryTeal = Color(0xFF2A7B76);
  static const Color softTealTint = Color(0xFFE3F2F0);
  static const Color slateDark = Color(0xFF263843);
  static const Color slateMuted = Color(0xFF5A717D);
  static const Color offWhite = Color(0xFFF5F9F8);
  static const Color cardSurface = Color(0xFFFFFFFF);
  static const Color borderSoft = Color(0xFFDCE7E5);
  static const Color cautionAmber = Color(0xFFB76E00);
  static const Color cautionBg = Color(0xFFFFF4E0);
  static const Color blockRose = Color(0xFFB33A3A);
  static const Color blockBg = Color(0xFFFDECEC);
  static const Color allowGreen = Color(0xFF216E4E);
  static const Color allowBg = Color(0xFFE3F5EC);

  static ThemeData get lightTheme {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: primaryTeal,
      brightness: Brightness.light,
      surface: offWhite,
    ).copyWith(
      primary: primaryTeal,
      secondary: slateMuted,
      surface: offWhite,
      onSurface: slateDark,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: offWhite,
      appBarTheme: const AppBarTheme(
        backgroundColor: cardSurface,
        foregroundColor: slateDark,
        elevation: 0,
        scrolledUnderElevation: 1,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: cardSurface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: borderSoft, width: 1),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: offWhite,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: borderSoft),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: borderSoft),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: primaryTeal, width: 1.5),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primaryTeal,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: primaryTeal,
          side: const BorderSide(color: primaryTeal),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
      ),
    );
  }
}
