import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/wellness_models.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';

final localCacheProvider = Provider<LocalCacheService>((ref) {
  return LocalCacheService();
});

final apiClientProvider = Provider<WellnessApiClient>((ref) {
  final cache = ref.watch(localCacheProvider);
  return WellnessApiClient(cache: cache);
});

class AuthSessionState {
  final bool isAuthenticated;
  final bool isDemoMode;
  final String? email;

  const AuthSessionState({
    required this.isAuthenticated,
    required this.isDemoMode,
    this.email,
  });

  const AuthSessionState.unauthenticated()
      : isAuthenticated = false,
        isDemoMode = false,
        email = null;
}

class AuthSessionNotifier extends StateNotifier<AuthSessionState> {
  final LocalCacheService _cache;

  AuthSessionNotifier(this._cache)
      : super(const AuthSessionState.unauthenticated()) {
    _restoreSession();
  }

  Future<void> _restoreSession() async {
    final isDemo = await _cache.isDemoSessionActive();
    final token = await _cache.readAuthToken();
    if (isDemo || (token != null && token.isNotEmpty)) {
      state = AuthSessionState(
        isAuthenticated: true,
        isDemoMode: isDemo,
        email: isDemo ? 'demo_student_001@hitam.edu.in' : null,
      );
    }
  }

  Future<void> continueAsDemoStudent() async {
    await _cache.saveAuthToken('mock-demo-token');
    await _cache.setDemoSession(true);
    state = const AuthSessionState(
      isAuthenticated: true,
      isDemoMode: true,
      email: 'demo_student_001@hitam.edu.in',
    );
  }

  Future<void> signInWithEmailShell({
    required String email,
    required String firebaseIdToken,
  }) async {
    await _cache.saveAuthToken(firebaseIdToken);
    await _cache.setDemoSession(false);
    state = AuthSessionState(
      isAuthenticated: true,
      isDemoMode: false,
      email: email,
    );
  }

  Future<void> signOut() async {
    await _cache.clearSession();
    state = const AuthSessionState.unauthenticated();
  }
}

final authSessionProvider =
    StateNotifierProvider<AuthSessionNotifier, AuthSessionState>((ref) {
  return AuthSessionNotifier(ref.watch(localCacheProvider));
});

class DashboardViewState {
  final DashboardData? data;
  final bool isOfflineCached;
  final String? cachedAt;
  final StudentAcademicMeta? academicMeta;

  const DashboardViewState({
    required this.data,
    this.isOfflineCached = false,
    this.cachedAt,
    this.academicMeta,
  });

  DashboardViewState copyWith({
    DashboardData? data,
    bool? isOfflineCached,
    String? cachedAt,
    StudentAcademicMeta? academicMeta,
  }) {
    return DashboardViewState(
      data: data ?? this.data,
      isOfflineCached: isOfflineCached ?? this.isOfflineCached,
      cachedAt: cachedAt ?? this.cachedAt,
      academicMeta: academicMeta ?? this.academicMeta,
    );
  }
}

class DashboardNotifier extends AsyncNotifier<DashboardViewState> {
  @override
  Future<DashboardViewState> build() async {
    return _fetchWithOfflineFallback();
  }

  Future<DashboardViewState> _fetchWithOfflineFallback() async {
    final api = ref.read(apiClientProvider);
    final cache = ref.read(localCacheProvider);
    final meta = await cache.readAcademicMeta();

    try {
      final fresh = await api.fetchDashboard();
      await cache.cacheDashboard(fresh);
      return DashboardViewState(
        data: fresh,
        isOfflineCached: false,
        academicMeta: meta,
      );
    } catch (err) {
      final cached = await cache.readCachedDashboard();
      if (cached != null) {
        return DashboardViewState(
          data: cached.data,
          isOfflineCached: true,
          cachedAt: cached.cachedAt,
          academicMeta: meta,
        );
      }
      rethrow;
    }
  }

  Future<void> refresh() async {
    state = const AsyncValue.loading();
    state = await AsyncValue.guard(_fetchWithOfflineFallback);
  }

  Future<void> updateFromPipeline(DashboardData dashboard) async {
    final cache = ref.read(localCacheProvider);
    await cache.cacheDashboard(dashboard);
    final meta = await cache.readAcademicMeta();
    state = AsyncValue.data(
      DashboardViewState(
        data: dashboard,
        isOfflineCached: false,
        academicMeta: meta,
      ),
    );
  }

  Future<void> submitFeedback({
    required int recommendationId,
    required int rating,
  }) async {
    final api = ref.read(apiClientProvider);
    final cache = ref.read(localCacheProvider);
    final updatedRec = await api.submitFeedback(
      recommendationId: recommendationId,
      userFeedback: rating,
    );

    final current = state.valueOrNull;
    if (current?.data != null) {
      final old = current!.data!;
      final updatedDashboard = DashboardData(
        user: old.user,
        baseline: old.baseline,
        trends7d: old.trends7d,
        streakCount: old.streakCount,
        latestPattern: old.latestPattern,
        latestRecommendation: updatedRec,
        nonDiagnosticNotice: old.nonDiagnosticNotice,
      );
      await cache.cacheDashboard(updatedDashboard);
      state = AsyncValue.data(
        current.copyWith(data: updatedDashboard, isOfflineCached: false),
      );
    }
  }
}

final dashboardProvider =
    AsyncNotifierProvider<DashboardNotifier, DashboardViewState>(
  DashboardNotifier.new,
);
