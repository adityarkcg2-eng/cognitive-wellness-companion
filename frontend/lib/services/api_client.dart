import 'package:dio/dio.dart';

import '../models/wellness_models.dart';
import 'local_cache.dart';

class WellnessApiClient {
  static const String defaultBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000/api/v1',
  );

  final Dio _dio;
  final LocalCacheService _cache;

  WellnessApiClient({
    required LocalCacheService cache,
    String baseUrl = defaultBaseUrl,
  })  : _cache = cache,
        _dio = Dio(
          BaseOptions(
            baseUrl: baseUrl,
            connectTimeout: const Duration(seconds: 8),
            receiveTimeout: const Duration(seconds: 12),
            headers: const {'Content-Type': 'application/json'},
          ),
        ) {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _cache.readAuthToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  Future<Map<String, dynamic>> checkHealth() async {
    final response = await _dio.get<Map<String, dynamic>>('/health');
    return response.data ?? <String, dynamic>{};
  }

  Future<UserProfile> submitOnboarding({
    required String fullName,
    String? email,
    required String consentRefId,
  }) async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/onboarding',
      data: {
        'full_name': fullName,
        if (email != null && email.trim().isNotEmpty) 'email': email.trim(),
        'consent_ref_id': consentRefId.trim(),
      },
    );
    return UserProfile.fromJson(response.data!);
  }

  Future<BaselineScores> submitBaseline({
    required List<int> pss10Items,
    required List<int> ipanasPaItems,
    required List<int> ipanasNaItems,
    required List<int> psqiComponents,
  }) async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/baseline',
      data: {
        'pss10_items': pss10Items,
        'ipanas_pa_items': ipanasPaItems,
        'ipanas_na_items': ipanasNaItems,
        'psqi_components': psqiComponents,
      },
    );
    return BaselineScores.fromJson(response.data!);
  }

  Future<void> submitSafetyScreen({
    required bool hasContraindications,
    required bool highRiskFlag,
    String? safetyNotes,
  }) async {
    await _dio.post<Map<String, dynamic>>(
      '/safety',
      data: {
        'has_contraindications': hasContraindications,
        'high_risk_flag': highRiskFlag,
        if (safetyNotes != null && safetyNotes.trim().isNotEmpty)
          'safety_notes': safetyNotes.trim(),
      },
    );
  }

  Future<DashboardData> submitDailyCheckin({
    required int sleepHours,
    required int sleepQuality,
    required int energy,
    required int focus,
    required int anxiety,
    String? notes,
  }) async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/checkins',
      data: {
        'sleep_hours': sleepHours,
        'sleep_quality': sleepQuality,
        'energy': energy,
        'focus': focus,
        'anxiety': anxiety,
        if (notes != null && notes.trim().isNotEmpty) 'notes': notes.trim(),
      },
    );
    final dashboardJson =
        response.data!['dashboard'] as Map<String, dynamic>;
    return DashboardData.fromJson(dashboardJson);
  }

  Future<DashboardData> fetchDashboard() async {
    final response = await _dio.get<Map<String, dynamic>>('/dashboard');
    return DashboardData.fromJson(response.data!);
  }

  Future<RecommendationData> submitFeedback({
    required int recommendationId,
    required int userFeedback,
  }) async {
    final response = await _dio.post<Map<String, dynamic>>(
      '/recommendations/$recommendationId/feedback',
      data: {'user_feedback': userFeedback},
    );
    return RecommendationData.fromJson(response.data!);
  }
}
