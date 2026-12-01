class UserProfile {
  final int id;
  final String firebaseUid;
  final String email;
  final String fullName;
  final String? consentRefId;
  final String role;
  final bool hasConsent;
  final bool hasSafetyScreen;

  const UserProfile({
    required this.id,
    required this.firebaseUid,
    required this.email,
    required this.fullName,
    required this.consentRefId,
    required this.role,
    required this.hasConsent,
    required this.hasSafetyScreen,
  });

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id'] as int,
      firebaseUid: json['firebase_uid'] as String,
      email: json['email'] as String,
      fullName: json['full_name'] as String,
      consentRefId: json['consent_ref_id'] as String?,
      role: json['role'] as String? ?? 'student',
      hasConsent: json['has_consent'] as bool? ?? false,
      hasSafetyScreen: json['has_safety_screen'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'firebase_uid': firebaseUid,
        'email': email,
        'full_name': fullName,
        'consent_ref_id': consentRefId,
        'role': role,
        'has_consent': hasConsent,
        'has_safety_screen': hasSafetyScreen,
      };
}

class BaselineScores {
  final int id;
  final int pss10Score;
  final int ipanasPaScore;
  final int ipanasNaScore;
  final int psqiScore;
  final String createdAt;

  const BaselineScores({
    required this.id,
    required this.pss10Score,
    required this.ipanasPaScore,
    required this.ipanasNaScore,
    required this.psqiScore,
    required this.createdAt,
  });

  factory BaselineScores.fromJson(Map<String, dynamic> json) {
    return BaselineScores(
      id: json['id'] as int,
      pss10Score: json['pss10_score'] as int,
      ipanasPaScore: json['ipanas_pa_score'] as int,
      ipanasNaScore: json['ipanas_na_score'] as int,
      psqiScore: json['psqi_score'] as int,
      createdAt: json['created_at'] as String,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'pss10_score': pss10Score,
        'ipanas_pa_score': ipanasPaScore,
        'ipanas_na_score': ipanasNaScore,
        'psqi_score': psqiScore,
        'created_at': createdAt,
      };
}

class TrendSeries7D {
  final List<String> dates;
  final List<int> sleepHours;
  final List<int> sleepQuality;
  final List<int> energy;
  final List<int> focus;
  final List<int> anxiety;

  const TrendSeries7D({
    required this.dates,
    required this.sleepHours,
    required this.sleepQuality,
    required this.energy,
    required this.focus,
    required this.anxiety,
  });

  factory TrendSeries7D.fromJson(Map<String, dynamic> json) {
    return TrendSeries7D(
      dates: List<String>.from(json['dates'] as List<dynamic>),
      sleepHours: List<int>.from(json['sleep_hours'] as List<dynamic>),
      sleepQuality: List<int>.from(json['sleep_quality'] as List<dynamic>),
      energy: List<int>.from(json['energy'] as List<dynamic>),
      focus: List<int>.from(json['focus'] as List<dynamic>),
      anxiety: List<int>.from(json['anxiety'] as List<dynamic>),
    );
  }

  Map<String, dynamic> toJson() => {
        'dates': dates,
        'sleep_hours': sleepHours,
        'sleep_quality': sleepQuality,
        'energy': energy,
        'focus': focus,
        'anxiety': anxiety,
      };
}

class PatternSummary {
  final int id;
  final int checkinId;
  final String sleepPattern;
  final String stressPattern;
  final String cognitivePattern;
  final String primaryLabel;
  final double confidence;
  final Map<String, dynamic> shapSummaryJson;

  const PatternSummary({
    required this.id,
    required this.checkinId,
    required this.sleepPattern,
    required this.stressPattern,
    required this.cognitivePattern,
    required this.primaryLabel,
    required this.confidence,
    required this.shapSummaryJson,
  });

  factory PatternSummary.fromJson(Map<String, dynamic> json) {
    return PatternSummary(
      id: json['id'] as int,
      checkinId: json['checkin_id'] as int,
      sleepPattern: json['sleep_pattern'] as String,
      stressPattern: json['stress_pattern'] as String,
      cognitivePattern: json['cognitive_pattern'] as String,
      primaryLabel: json['primary_label'] as String,
      confidence: (json['confidence'] as num).toDouble(),
      shapSummaryJson: Map<String, dynamic>.from(
        json['shap_summary_json'] as Map<dynamic, dynamic>,
      ),
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'checkin_id': checkinId,
        'sleep_pattern': sleepPattern,
        'stress_pattern': stressPattern,
        'cognitive_pattern': cognitivePattern,
        'primary_label': primaryLabel,
        'confidence': confidence,
        'shap_summary_json': shapSummaryJson,
      };
}

class RecommendationData {
  final int id;
  final int patternId;
  final String safetyDecision;
  final String safetyReason;
  final String practiceTitle;
  final String explanationNarrative;
  final int? userFeedback;
  final String createdAt;

  const RecommendationData({
    required this.id,
    required this.patternId,
    required this.safetyDecision,
    required this.safetyReason,
    required this.practiceTitle,
    required this.explanationNarrative,
    required this.userFeedback,
    required this.createdAt,
  });

  factory RecommendationData.fromJson(Map<String, dynamic> json) {
    return RecommendationData(
      id: json['id'] as int,
      patternId: json['pattern_id'] as int,
      safetyDecision: json['safety_decision'] as String,
      safetyReason: json['safety_reason'] as String,
      practiceTitle: json['practice_title'] as String,
      explanationNarrative: json['explanation_narrative'] as String,
      userFeedback: json['user_feedback'] as int?,
      createdAt: json['created_at'] as String,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'pattern_id': patternId,
        'safety_decision': safetyDecision,
        'safety_reason': safetyReason,
        'practice_title': practiceTitle,
        'explanation_narrative': explanationNarrative,
        'user_feedback': userFeedback,
        'created_at': createdAt,
      };

  RecommendationData copyWith({int? userFeedback}) {
    return RecommendationData(
      id: id,
      patternId: patternId,
      safetyDecision: safetyDecision,
      safetyReason: safetyReason,
      practiceTitle: practiceTitle,
      explanationNarrative: explanationNarrative,
      userFeedback: userFeedback ?? this.userFeedback,
      createdAt: createdAt,
    );
  }
}

class DashboardData {
  final UserProfile user;
  final BaselineScores? baseline;
  final TrendSeries7D trends7d;
  final int streakCount;
  final PatternSummary? latestPattern;
  final RecommendationData? latestRecommendation;
  final String nonDiagnosticNotice;

  const DashboardData({
    required this.user,
    required this.baseline,
    required this.trends7d,
    required this.streakCount,
    required this.latestPattern,
    required this.latestRecommendation,
    required this.nonDiagnosticNotice,
  });

  factory DashboardData.fromJson(Map<String, dynamic> json) {
    return DashboardData(
      user: UserProfile.fromJson(json['user'] as Map<String, dynamic>),
      baseline: json['baseline'] != null
          ? BaselineScores.fromJson(json['baseline'] as Map<String, dynamic>)
          : null,
      trends7d:
          TrendSeries7D.fromJson(json['trends_7d'] as Map<String, dynamic>),
      streakCount: json['streak_count'] as int? ?? 0,
      latestPattern: json['latest_pattern'] != null
          ? PatternSummary.fromJson(
              json['latest_pattern'] as Map<String, dynamic>,
            )
          : null,
      latestRecommendation: json['latest_recommendation'] != null
          ? RecommendationData.fromJson(
              json['latest_recommendation'] as Map<String, dynamic>,
            )
          : null,
      nonDiagnosticNotice: json['non_diagnostic_notice'] as String? ??
          'Self-management wellness companion only — not a medical diagnosis or treatment tool.',
    );
  }

  Map<String, dynamic> toJson() => {
        'user': user.toJson(),
        'baseline': baseline?.toJson(),
        'trends_7d': trends7d.toJson(),
        'streak_count': streakCount,
        'latest_pattern': latestPattern?.toJson(),
        'latest_recommendation': latestRecommendation?.toJson(),
        'non_diagnostic_notice': nonDiagnosticNotice,
      };
}

class StudentAcademicMeta {
  final String branch;
  final String academicYear;

  const StudentAcademicMeta({
    required this.branch,
    required this.academicYear,
  });
}
