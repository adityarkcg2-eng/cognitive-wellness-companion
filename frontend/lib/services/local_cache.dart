import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/wellness_models.dart';

class LocalCacheService {
  static const _tokenKey = 'auth_bearer_token';
  static const _demoModeKey = 'demo_session_active';
  static const _dashboardCacheKey = 'cached_dashboard_json';
  static const _dashboardCachedAtKey = 'cached_dashboard_at';
  static const _branchKey = 'student_branch';
  static const _yearKey = 'student_academic_year';

  final FlutterSecureStorage _secureStorage = const FlutterSecureStorage();

  Future<void> saveAuthToken(String token) async {
    await _secureStorage.write(key: _tokenKey, value: token);
  }

  Future<String?> readAuthToken() async {
    return _secureStorage.read(key: _tokenKey);
  }

  Future<void> setDemoSession(bool active) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_demoModeKey, active);
  }

  Future<bool> isDemoSessionActive() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool(_demoModeKey) ?? false;
  }

  Future<void> clearSession() async {
    await _secureStorage.delete(key: _tokenKey);
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_demoModeKey);
  }

  Future<void> saveAcademicMeta({
    required String branch,
    required String academicYear,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_branchKey, branch);
    await prefs.setString(_yearKey, academicYear);
  }

  Future<StudentAcademicMeta?> readAcademicMeta() async {
    final prefs = await SharedPreferences.getInstance();
    final branch = prefs.getString(_branchKey);
    final year = prefs.getString(_yearKey);
    if (branch == null || year == null) return null;
    return StudentAcademicMeta(branch: branch, academicYear: year);
  }

  Future<void> cacheDashboard(DashboardData dashboard) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_dashboardCacheKey, jsonEncode(dashboard.toJson()));
    await prefs.setString(
      _dashboardCachedAtKey,
      DateTime.now().toIso8601String(),
    );
  }

  Future<({DashboardData data, String? cachedAt})?> readCachedDashboard() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_dashboardCacheKey);
    if (raw == null || raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw) as Map<String, dynamic>;
      return (
        data: DashboardData.fromJson(decoded),
        cachedAt: prefs.getString(_dashboardCachedAtKey),
      );
    } catch (_) {
      return null;
    }
  }
}
