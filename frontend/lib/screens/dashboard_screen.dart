import 'package:fl_chart/fl_chart.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../models/wellness_models.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class DashboardScreen extends ConsumerWidget {
  const DashboardScreen({super.key});

  Color _safetyBg(String decision) {
    switch (decision) {
      case 'ALLOW':
        return WellnessTheme.allowBg;
      case 'CAUTION':
        return WellnessTheme.cautionBg;
      case 'BLOCK':
      case 'ESCALATE':
        return WellnessTheme.blockBg;
      default:
        return WellnessTheme.softTealTint;
    }
  }

  Color _safetyFg(String decision) {
    switch (decision) {
      case 'ALLOW':
        return WellnessTheme.allowGreen;
      case 'CAUTION':
        return WellnessTheme.cautionAmber;
      case 'BLOCK':
      case 'ESCALATE':
        return WellnessTheme.blockRose;
      default:
        return WellnessTheme.primaryTeal;
    }
  }

  String _formatLabel(String raw) {
    return raw
        .split('_')
        .map((w) => w.isEmpty ? '' : '${w[0].toUpperCase()}${w.substring(1)}')
        .join(' ');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final asyncDash = ref.watch(dashboardProvider);

    return WellnessShell(
      title: 'Student Wellness Dashboard',
      actions: [
        IconButton(
          tooltip: 'Refresh Dashboard',
          onPressed: () => ref.read(dashboardProvider.notifier).refresh(),
          icon: const Icon(Icons.refresh),
        ),
        TextButton.icon(
          onPressed: () => context.go('/checkin'),
          icon: const Icon(Icons.add_circle_outline, size: 18),
          label: const Text('Check-In'),
        ),
        PopupMenuButton<String>(
          onSelected: (route) async {
            if (route == '/logout') {
              await ref.read(authSessionProvider.notifier).signOut();
              if (context.mounted) context.go('/login');
            } else {
              context.go(route);
            }
          },
          itemBuilder: (context) => const [
            PopupMenuItem(value: '/onboarding', child: Text('Onboarding')),
            PopupMenuItem(value: '/baseline', child: Text('Set B Baseline')),
            PopupMenuItem(value: '/safety', child: Text('Safety Screen')),
            PopupMenuDivider(),
            PopupMenuItem(value: '/logout', child: Text('Sign Out')),
          ],
        ),
      ],
      child: asyncDash.when(
        loading: () => const Padding(
          padding: EdgeInsets.all(48),
          child: Center(child: CircularProgressIndicator()),
        ),
        error: (err, _) => Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Backend Unreachable & No Offline Cache Yet',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: WellnessTheme.blockRose,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Start FastAPI on http://localhost:8000/api/v1 and refresh, or submit your first check-in. ($err)',
                  style: const TextStyle(color: WellnessTheme.slateMuted),
                ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 12,
                  children: [
                    FilledButton(
                      onPressed: () =>
                          ref.read(dashboardProvider.notifier).refresh(),
                      child: const Text('Retry Connection'),
                    ),
                    OutlinedButton(
                      onPressed: () => context.go('/checkin'),
                      child: const Text('Go to Check-In'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        data: (viewState) {
          final data = viewState.data!;
          final meta = viewState.academicMeta;
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (viewState.isOfflineCached)
                Container(
                  margin: const EdgeInsets.only(bottom: 14),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: WellnessTheme.cautionBg,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: WellnessTheme.cautionAmber.withValues(alpha: 0.4),
                    ),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.cloud_off_outlined,
                        color: WellnessTheme.cautionAmber,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Offline Cached Mode: Showing last synced dashboard'
                          '${viewState.cachedAt != null ? ' (${viewState.cachedAt})' : ''}.',
                          style: const TextStyle(
                            color: WellnessTheme.cautionAmber,
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              _HeaderSummaryRow(data: data, meta: meta),
              const SizedBox(height: 16),
              _RecommendationCard(
                recommendation: data.latestRecommendation,
                pattern: data.latestPattern,
                safetyBg: _safetyBg,
                safetyFg: _safetyFg,
                formatLabel: _formatLabel,
                onFeedback: (recId, rating) async {
                  await ref
                      .read(dashboardProvider.notifier)
                      .submitFeedback(recommendationId: recId, rating: rating);
                },
              ),
              const SizedBox(height: 16),
              _TrendChartCard(trends: data.trends7d),
              const SizedBox(height: 16),
              _BaselineSummarySection(baseline: data.baseline),
            ],
          );
        },
      ),
    );
  }
}

class _HeaderSummaryRow extends StatelessWidget {
  final DashboardData data;
  final StudentAcademicMeta? meta;

  const _HeaderSummaryRow({required this.data, required this.meta});

  @override
  Widget build(BuildContext context) {
    final subtitleParts = <String>[
      data.user.email,
      if (meta != null) '${meta!.branch} · ${meta!.academicYear}',
    ];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Wrap(
          spacing: 16,
          runSpacing: 12,
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Hello, ${data.user.fullName}',
                  style: const TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                    color: WellnessTheme.slateDark,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  subtitleParts.join('  •  '),
                  style: const TextStyle(
                    fontSize: 13,
                    color: WellnessTheme.slateMuted,
                  ),
                ),
              ],
            ),
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  decoration: BoxDecoration(
                    color: WellnessTheme.softTealTint,
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.local_fire_department_outlined,
                        color: WellnessTheme.primaryTeal,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        '${data.streakCount}-Day Streak',
                        style: const TextStyle(
                          fontWeight: FontWeight.w700,
                          color: WellnessTheme.primaryTeal,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 10),
                FilledButton.icon(
                  onPressed: () => context.go('/checkin'),
                  icon: const Icon(Icons.edit_calendar_outlined, size: 18),
                  label: const Text('New Check-In'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _RecommendationCard extends StatelessWidget {
  final RecommendationData? recommendation;
  final PatternSummary? pattern;
  final Color Function(String) safetyBg;
  final Color Function(String) safetyFg;
  final String Function(String) formatLabel;
  final Future<void> Function(int recId, int rating) onFeedback;

  const _RecommendationCard({
    required this.recommendation,
    required this.pattern,
    required this.safetyBg,
    required this.safetyFg,
    required this.formatLabel,
    required this.onFeedback,
  });

  @override
  Widget build(BuildContext context) {
    if (recommendation == null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(22),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Personalized Routine Card',
                style: TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                  color: WellnessTheme.slateDark,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Submit your first 30-second daily check-in to generate your pattern summary and safety-verified practice.',
                style: TextStyle(color: WellnessTheme.slateMuted),
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: () => context.go('/checkin'),
                child: const Text('Log First Check-In'),
              ),
            ],
          ),
        ),
      );
    }

    final rec = recommendation!;
    final decision = rec.safetyDecision;
    final drivers = (pattern?.shapSummaryJson['top_drivers'] as List<dynamic>?)
            ?.cast<Map<String, dynamic>>() ??
        const [];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                if (pattern != null)
                  Chip(
                    avatar: const Icon(
                      Icons.insights_outlined,
                      size: 16,
                      color: WellnessTheme.primaryTeal,
                    ),
                    backgroundColor: WellnessTheme.softTealTint,
                    side: BorderSide.none,
                    label: Text(
                      'Pattern: ${formatLabel(pattern!.primaryLabel)}',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: WellnessTheme.primaryTeal,
                      ),
                    ),
                  ),
                Chip(
                  avatar: Icon(
                    decision == 'ALLOW'
                        ? Icons.verified_user_outlined
                        : Icons.shield_outlined,
                    size: 16,
                    color: safetyFg(decision),
                  ),
                  backgroundColor: safetyBg(decision),
                  side: BorderSide.none,
                  label: Text(
                    'Safety Gate: $decision',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      color: safetyFg(decision),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              rec.practiceTitle,
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: WellnessTheme.slateDark,
              ),
            ),
            const SizedBox(height: 10),
            Text(
              rec.explanationNarrative,
              style: const TextStyle(
                fontSize: 14,
                height: 1.5,
                color: WellnessTheme.slateDark,
              ),
            ),
            if (decision == 'BLOCK') ...[
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: () => context.go('/safety'),
                icon: const Icon(Icons.shield_outlined),
                label: const Text('Complete Safety Screen Now'),
              ),
            ],
            const SizedBox(height: 16),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: WellnessTheme.offWhite,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: WellnessTheme.borderSoft),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Why this was suggested',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: WellnessTheme.slateDark,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    rec.safetyReason,
                    style: const TextStyle(
                      fontSize: 12,
                      color: WellnessTheme.slateMuted,
                    ),
                  ),
                  if (drivers.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: drivers.map((d) {
                        final feat = d['feature']?.toString() ?? '';
                        final contrib = (d['contribution'] as num?)?.toDouble() ?? 0.0;
                        final sign = contrib >= 0 ? '+' : '';
                        return Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          decoration: BoxDecoration(
                            color: WellnessTheme.cardSurface,
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: WellnessTheme.borderSoft),
                          ),
                          child: Text(
                            '$feat: $sign${contrib.toStringAsFixed(2)}',
                            style: const TextStyle(
                              fontSize: 11,
                              color: WellnessTheme.slateDark,
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                  ],
                ],
              ),
            ),
            if (decision == 'ALLOW' || decision == 'CAUTION') ...[
              const SizedBox(height: 16),
              const Text(
                'Did this help?',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: WellnessTheme.slateDark,
                ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 10,
                runSpacing: 8,
                children: [
                  _FeedbackButton(
                    emoji: '😕',
                    label: 'Not helpful',
                    selected: rec.userFeedback == 1,
                    onTap: () => onFeedback(rec.id, 1),
                  ),
                  _FeedbackButton(
                    emoji: '🙂',
                    label: 'Somewhat',
                    selected: rec.userFeedback == 2,
                    onTap: () => onFeedback(rec.id, 2),
                  ),
                  _FeedbackButton(
                    emoji: '🌟',
                    label: 'Very helpful',
                    selected: rec.userFeedback == 3,
                    onTap: () => onFeedback(rec.id, 3),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _FeedbackButton extends StatelessWidget {
  final String emoji;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _FeedbackButton({
    required this.emoji,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return OutlinedButton(
      onPressed: onTap,
      style: OutlinedButton.styleFrom(
        backgroundColor:
            selected ? WellnessTheme.softTealTint : WellnessTheme.cardSurface,
        side: BorderSide(
          color: selected ? WellnessTheme.primaryTeal : WellnessTheme.borderSoft,
          width: selected ? 1.5 : 1,
        ),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      ),
      child: Text(
        '$emoji  $label',
        style: TextStyle(
          fontSize: 13,
          fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
          color: selected ? WellnessTheme.primaryTeal : WellnessTheme.slateDark,
        ),
      ),
    );
  }
}

class _TrendChartCard extends StatelessWidget {
  final TrendSeries7D trends;

  const _TrendChartCard({required this.trends});

  List<FlSpot> _toSpots(List<int> values) {
    return List.generate(
      values.length,
      (idx) => FlSpot(idx.toDouble(), values[idx].toDouble()),
    );
  }

  LineChartBarData _series(List<int> values, Color color) {
    return LineChartBarData(
      spots: _toSpots(values),
      isCurved: true,
      color: color,
      barWidth: 3,
      dotData: const FlDotData(show: true),
    );
  }

  @override
  Widget build(BuildContext context) {
    final hasPoints = trends.dates.isNotEmpty;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              '7-Day Wellness Trend',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w700,
                color: WellnessTheme.slateDark,
              ),
            ),
            const SizedBox(height: 8),
            const Wrap(
              spacing: 14,
              runSpacing: 6,
              children: [
                _LegendDot(color: Color(0xFF2A7B76), label: 'Sleep Quality'),
                _LegendDot(color: Color(0xFF2D7FF9), label: 'Energy'),
                _LegendDot(color: Color(0xFF6B5CE7), label: 'Focus'),
                _LegendDot(color: Color(0xFFD97706), label: 'Tension/Anxiety'),
              ],
            ),
            const SizedBox(height: 18),
            if (!hasPoints)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 28),
                child: Center(
                  child: Text(
                    'No check-in points yet. Submit a check-in to plot your 7-day trend.',
                    style: TextStyle(color: WellnessTheme.slateMuted),
                  ),
                ),
              )
            else
              SizedBox(
                height: 220,
                child: LineChart(
                  LineChartData(
                    minY: 1,
                    maxY: 5,
                    minX: 0,
                    maxX: trends.dates.length > 1
                        ? (trends.dates.length - 1).toDouble()
                        : 1,
                    gridData: const FlGridData(show: true),
                    borderData: FlBorderData(
                      show: true,
                      border: Border.all(color: WellnessTheme.borderSoft),
                    ),
                    titlesData: FlTitlesData(
                      topTitles: const AxisTitles(
                        sideTitles: SideTitles(showTitles: false),
                      ),
                      rightTitles: const AxisTitles(
                        sideTitles: SideTitles(showTitles: false),
                      ),
                      leftTitles: const AxisTitles(
                        sideTitles: SideTitles(
                          showTitles: true,
                          interval: 1,
                          reservedSize: 28,
                        ),
                      ),
                      bottomTitles: AxisTitles(
                        sideTitles: SideTitles(
                          showTitles: true,
                          interval: 1,
                          reservedSize: 28,
                          getTitlesWidget: (value, meta) {
                            final idx = value.round();
                            if (idx < 0 || idx >= trends.dates.length) {
                              return const SizedBox.shrink();
                            }
                            final raw = trends.dates[idx];
                            final shortDate =
                                raw.length >= 10 ? raw.substring(5) : raw;
                            return Padding(
                              padding: const EdgeInsets.only(top: 6),
                              child: Text(
                                shortDate,
                                style: const TextStyle(
                                  fontSize: 10,
                                  color: WellnessTheme.slateMuted,
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ),
                    lineBarsData: [
                      _series(trends.sleepQuality, const Color(0xFF2A7B76)),
                      _series(trends.energy, const Color(0xFF2D7FF9)),
                      _series(trends.focus, const Color(0xFF6B5CE7)),
                      _series(trends.anxiety, const Color(0xFFD97706)),
                    ],
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _LegendDot extends StatelessWidget {
  final Color color;
  final String label;

  const _LegendDot({required this.color, required this.label});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 10,
          height: 10,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: 6),
        Text(
          label,
          style: const TextStyle(
            fontSize: 12,
            color: WellnessTheme.slateMuted,
          ),
        ),
      ],
    );
  }
}

class _BaselineSummarySection extends StatelessWidget {
  final BaselineScores? baseline;

  const _BaselineSummarySection({required this.baseline});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Set B Baseline Summary',
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: WellnessTheme.slateDark,
                  ),
                ),
                TextButton(
                  onPressed: () => context.go('/baseline'),
                  child: Text(baseline == null ? 'Complete Baseline' : 'Retake'),
                ),
              ],
            ),
            const SizedBox(height: 10),
            if (baseline == null)
              const Text(
                'No Set B baseline submitted yet (PSS-10, I-PANAS-SF, PSQI).',
                style: TextStyle(color: WellnessTheme.slateMuted),
              )
            else
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  _MetricTile(
                    title: 'PSS-10 Stress',
                    value: '${baseline!.pss10Score} / 40',
                    caption: 'Perceived stress load',
                  ),
                  _MetricTile(
                    title: 'I-PANAS-SF (PA / NA)',
                    value:
                        '${baseline!.ipanasPaScore} / ${baseline!.ipanasNaScore}',
                    caption: 'Positive vs. negative affect (5–25)',
                  ),
                  _MetricTile(
                    title: 'PSQI Sleep Index',
                    value: '${baseline!.psqiScore} / 21',
                    caption: 'Baseline sleep hygiene score',
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  final String title;
  final String value;
  final String caption;

  const _MetricTile({
    required this.title,
    required this.value,
    required this.caption,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 230,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: WellnessTheme.offWhite,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: WellnessTheme.borderSoft),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: WellnessTheme.slateMuted,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: WellnessTheme.primaryTeal,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            caption,
            style: const TextStyle(
              fontSize: 11,
              color: WellnessTheme.slateMuted,
            ),
          ),
        ],
      ),
    );
  }
}
