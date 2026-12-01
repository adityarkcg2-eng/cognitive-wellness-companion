import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class CheckinScreen extends ConsumerStatefulWidget {
  const CheckinScreen({super.key});

  @override
  ConsumerState<CheckinScreen> createState() => _CheckinScreenState();
}

class _CheckinScreenState extends ConsumerState<CheckinScreen> {
  int _sleepHours = 3;
  int _sleepQuality = 3;
  int _energy = 3;
  int _focus = 3;
  int _anxiety = 2;
  final _notesController = TextEditingController();
  bool _submitting = false;
  String? _errorText;

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submitCheckin() async {
    setState(() {
      _submitting = true;
      _errorText = null;
    });
    try {
      final dashboard = await ref.read(apiClientProvider).submitDailyCheckin(
            sleepHours: _sleepHours,
            sleepQuality: _sleepQuality,
            energy: _energy,
            focus: _focus,
            anxiety: _anxiety,
            notes: _notesController.text.trim(),
          );
      await ref.read(dashboardProvider.notifier).updateFromPipeline(dashboard);
      if (!mounted) return;
      context.go('/dashboard');
    } catch (e) {
      setState(() {
        _errorText =
            'Unable to submit daily check-in. Ensure FastAPI is running on localhost:8000. ($e)';
      });
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  Widget _buildSliderCard({
    required String title,
    required IconData icon,
    required int value,
    required List<String> anchors,
    required ValueChanged<int> onChanged,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(icon, size: 20, color: WellnessTheme.primaryTeal),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      title,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w600,
                        color: WellnessTheme.slateDark,
                      ),
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: WellnessTheme.softTealTint,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Text(
                      '$value / 5 · ${anchors[value - 1]}',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: WellnessTheme.primaryTeal,
                      ),
                    ),
                  ),
                ],
              ),
              Slider(
                value: value.toDouble(),
                min: 1,
                max: 5,
                divisions: 4,
                activeColor: WellnessTheme.primaryTeal,
                label: '$value (${anchors[value - 1]})',
                onChanged: (v) => onChanged(v.round()),
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    '1 = ${anchors.first}',
                    style: const TextStyle(
                      fontSize: 11,
                      color: WellnessTheme.slateMuted,
                    ),
                  ),
                  Text(
                    '5 = ${anchors.last}',
                    style: const TextStyle(
                      fontSize: 11,
                      color: WellnessTheme.slateMuted,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return WellnessShell(
      title: '30-Second Daily State Check-In',
      actions: [
        TextButton(
          onPressed: () => context.go('/dashboard'),
          child: const Text('Dashboard'),
        ),
      ],
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'How are your focus, energy, and rest rhythms today?',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w700,
              color: WellnessTheme.slateDark,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Slide each metric from 1 to 5 to update your trend chart and receive a safety-verified focus routine.',
            style: TextStyle(
              fontSize: 14,
              color: WellnessTheme.slateMuted,
            ),
          ),
          const SizedBox(height: 16),
          _buildSliderCard(
            title: 'Sleep Duration (sleep_hours)',
            icon: Icons.bedtime_outlined,
            value: _sleepHours,
            anchors: const ['<4h', '4–5h', '6h', '7h', '8h+'],
            onChanged: (v) => setState(() => _sleepHours = v),
          ),
          _buildSliderCard(
            title: 'Sleep Quality (sleep_quality)',
            icon: Icons.nights_stay_outlined,
            value: _sleepQuality,
            anchors: const ['Very Poor', 'Poor', 'Fair', 'Good', 'Very Good'],
            onChanged: (v) => setState(() => _sleepQuality = v),
          ),
          _buildSliderCard(
            title: 'Physical & Mental Energy (energy)',
            icon: Icons.battery_charging_full_outlined,
            value: _energy,
            anchors: const [
              'Exhausted',
              'Low',
              'Moderate',
              'Refreshed',
              'Energized',
            ],
            onChanged: (v) => setState(() => _energy = v),
          ),
          _buildSliderCard(
            title: 'Study Focus (focus)',
            icon: Icons.center_focus_strong_outlined,
            value: _focus,
            anchors: const [
              'Scattered',
              'Distracted',
              'Steady',
              'Sharp',
              'Deep Focus',
            ],
            onChanged: (v) => setState(() => _focus = v),
          ),
          _buildSliderCard(
            title: 'Restlessness / Tension (anxiety)',
            icon: Icons.waves_outlined,
            value: _anxiety,
            anchors: const ['Calm', 'Mild', 'Noticeable', 'Elevated', 'Very High'],
            onChanged: (v) => setState(() => _anxiety = v),
          ),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: TextField(
                controller: _notesController,
                maxLines: 2,
                decoration: const InputDecoration(
                  labelText: 'Optional Short Reflection Note',
                  hintText:
                      'e.g., Preparing for DSA lab, felt distracted after lunch',
                  prefixIcon: Icon(Icons.edit_note_outlined),
                ),
              ),
            ),
          ),
          if (_errorText != null) ...[
            const SizedBox(height: 12),
            Text(
              _errorText!,
              style: const TextStyle(color: WellnessTheme.blockRose),
            ),
          ],
          const SizedBox(height: 18),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: _submitting ? null : _submitCheckin,
              icon: const Icon(Icons.auto_awesome_outlined),
              label: Text(
                _submitting
                    ? 'Running Pattern & Safety Pipeline...'
                    : 'Submit Check-In',
              ),
            ),
          ),
        ],
      ),
    );
  }
}
