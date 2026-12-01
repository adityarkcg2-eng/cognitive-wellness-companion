import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class BaselineScreen extends ConsumerStatefulWidget {
  const BaselineScreen({super.key});

  @override
  ConsumerState<BaselineScreen> createState() => _BaselineScreenState();
}

class _BaselineScreenState extends ConsumerState<BaselineScreen> {
  int _stepIndex = 0;
  bool _submitting = false;
  String? _errorText;

  // Step 1: PSS-10 (10 items, 0..4)
  final List<int> _pss10 = List<int>.filled(10, 2);
  // Step 2: I-PANAS-SF (5 PA + 5 NA, 1..5)
  final List<int> _panasPa = List<int>.filled(5, 3);
  final List<int> _panasNa = List<int>.filled(5, 2);
  // Step 3: PSQI Short Form (7 components, 0..3)
  final List<int> _psqi = List<int>.filled(7, 1);

  static const _pssQuestions = [
    '1. Upset because something happened unexpectedly?',
    '2. Felt unable to control important things in your study/life?',
    '3. Felt nervous or stressed?',
    '4. Felt confident about your ability to handle personal tasks?',
    '5. Felt that things were going your way?',
    '6. Found that you could not cope with all the things you had to do?',
    '7. Been able to control irritations in your routine?',
    '8. Felt that you were on top of things?',
    '9. Angered because of things outside your control?',
    '10. Felt difficulties piling up so high you could not overcome them?',
  ];

  static const _pssLabels = [
    '0 Never',
    '1 Almost Never',
    '2 Sometimes',
    '3 Fairly Often',
    '4 Very Often',
  ];

  static const _paItems = [
    'Active',
    'Alert',
    'Attentive',
    'Determined',
    'Inspired',
  ];

  static const _naItems = [
    'Afraid',
    'Ashamed',
    'Hostile',
    'Nervous',
    'Upset',
  ];

  static const _panasLabels = [
    '1 Very slightly',
    '2 A little',
    '3 Moderately',
    '4 Quite a bit',
    '5 Extremely',
  ];

  static const _psqiLabels = [
    'Subjective sleep quality (0 Very good .. 3 Very poor)',
    'Time to fall asleep / sleep latency (0 Quick .. 3 Very delayed)',
    'Sleep duration adequacy (0 7+ hrs .. 3 <5 hrs)',
    'Habitual sleep efficiency (0 >85% .. 3 <65%)',
    'Nighttime sleep disturbances (0 None .. 3 Frequent)',
    'Sleep routine aids needed (0 Never .. 3 3+ times/wk)',
    'Daytime sleepiness / focus drag (0 None .. 3 High)',
  ];

  Future<void> _submitBaseline() async {
    setState(() {
      _submitting = true;
      _errorText = null;
    });
    try {
      await ref.read(apiClientProvider).submitBaseline(
            pss10Items: _pss10,
            ipanasPaItems: _panasPa,
            ipanasNaItems: _panasNa,
            psqiComponents: _psqi,
          );
      if (!mounted) return;
      context.go('/safety');
    } catch (e) {
      setState(() => _errorText = 'Failed to submit baseline: $e');
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  Widget _buildRadioGroup({
    required String label,
    required int currentValue,
    required List<String> optionLabels,
    required int minValue,
    required ValueChanged<int> onChanged,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              fontWeight: FontWeight.w600,
              color: WellnessTheme.slateDark,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: List.generate(optionLabels.length, (idx) {
              final value = minValue + idx;
              final selected = currentValue == value;
              return ChoiceChip(
                label: Text(optionLabels[idx]),
                selected: selected,
                selectedColor: WellnessTheme.softTealTint,
                labelStyle: TextStyle(
                  fontSize: 12,
                  color: selected
                      ? WellnessTheme.primaryTeal
                      : WellnessTheme.slateDark,
                  fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
                ),
                onSelected: (_) => onChanged(value),
              );
            }),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final progress = (_stepIndex + 1) / 3.0;
    const stepTitles = [
      'PSS-10 Perceived Stress Reflection (0–4)',
      'I-PANAS-SF Mood & Energy Affect (1–5)',
      'PSQI Short Form Sleep Hygiene (0–3)',
    ];

    return WellnessShell(
      title: 'Step 2 · Set B Baseline Assessment',
      actions: [
        TextButton(
          onPressed: () => context.go('/dashboard'),
          child: const Text('Dashboard'),
        ),
      ],
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Section ${_stepIndex + 1} of 3',
                        style: const TextStyle(
                          fontWeight: FontWeight.w700,
                          color: WellnessTheme.primaryTeal,
                        ),
                      ),
                      Text(
                        '${(progress * 100).round()}% Complete',
                        style: const TextStyle(
                          fontSize: 12,
                          color: WellnessTheme.slateMuted,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: LinearProgressIndicator(
                      value: progress,
                      minHeight: 8,
                      backgroundColor: WellnessTheme.softTealTint,
                      color: WellnessTheme.primaryTeal,
                    ),
                  ),
                  const SizedBox(height: 14),
                  Text(
                    stepTitles[_stepIndex],
                    style: const TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                      color: WellnessTheme.slateDark,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (_stepIndex == 0)
                    ...List.generate(
                      _pssQuestions.length,
                      (i) => _buildRadioGroup(
                        label: _pssQuestions[i],
                        currentValue: _pss10[i],
                        optionLabels: _pssLabels,
                        minValue: 0,
                        onChanged: (v) => setState(() => _pss10[i] = v),
                      ),
                    ),
                  if (_stepIndex == 1) ...[
                    const Text(
                      'Positive Affect Items (Past Few Weeks)',
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: WellnessTheme.primaryTeal,
                      ),
                    ),
                    const SizedBox(height: 10),
                    ...List.generate(
                      _paItems.length,
                      (i) => _buildRadioGroup(
                        label: '${i + 1}. ${_paItems[i]}',
                        currentValue: _panasPa[i],
                        optionLabels: _panasLabels,
                        minValue: 1,
                        onChanged: (v) => setState(() => _panasPa[i] = v),
                      ),
                    ),
                    const Divider(height: 24),
                    const Text(
                      'Negative Affect Items (Past Few Weeks)',
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: WellnessTheme.slateDark,
                      ),
                    ),
                    const SizedBox(height: 10),
                    ...List.generate(
                      _naItems.length,
                      (i) => _buildRadioGroup(
                        label: '${i + 6}. ${_naItems[i]}',
                        currentValue: _panasNa[i],
                        optionLabels: _panasLabels,
                        minValue: 1,
                        onChanged: (v) => setState(() => _panasNa[i] = v),
                      ),
                    ),
                  ],
                  if (_stepIndex == 2)
                    ...List.generate(
                      _psqiLabels.length,
                      (i) => _buildRadioGroup(
                        label: '${i + 1}. ${_psqiLabels[i]}',
                        currentValue: _psqi[i],
                        optionLabels: const ['0', '1', '2', '3'],
                        minValue: 0,
                        onChanged: (v) => setState(() => _psqi[i] = v),
                      ),
                    ),
                  if (_errorText != null) ...[
                    const SizedBox(height: 10),
                    Text(
                      _errorText!,
                      style: const TextStyle(color: WellnessTheme.blockRose),
                    ),
                  ],
                  const SizedBox(height: 12),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      if (_stepIndex > 0)
                        OutlinedButton(
                          onPressed: () => setState(() => _stepIndex--),
                          child: const Text('Previous'),
                        )
                      else
                        TextButton(
                          onPressed: () => context.go('/safety'),
                          child: const Text('Skip to Safety Check'),
                        ),
                      if (_stepIndex < 2)
                        FilledButton(
                          onPressed: () => setState(() => _stepIndex++),
                          child: const Text('Next Section'),
                        )
                      else
                        FilledButton.icon(
                          onPressed: _submitting ? null : _submitBaseline,
                          icon: const Icon(Icons.check_circle_outline),
                          label: Text(_submitting
                              ? 'Calculating Baseline...'
                              : 'Save Baseline & Continue'),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
