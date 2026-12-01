import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class SafetyScreen extends ConsumerStatefulWidget {
  const SafetyScreen({super.key});

  @override
  ConsumerState<SafetyScreen> createState() => _SafetyScreenState();
}

class _SafetyScreenState extends ConsumerState<SafetyScreen> {
  bool _hasContraindications = false;
  bool _highRiskFlag = false;
  final _notesController = TextEditingController();
  bool _submitting = false;
  String? _errorText;

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submitSafety() async {
    setState(() {
      _submitting = true;
      _errorText = null;
    });
    try {
      await ref.read(apiClientProvider).submitSafetyScreen(
            hasContraindications: _hasContraindications,
            highRiskFlag: _highRiskFlag,
            safetyNotes: _notesController.text.trim(),
          );
      if (!mounted) return;
      context.go('/checkin');
    } catch (e) {
      setState(() => _errorText = 'Could not save safety screen: $e');
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return WellnessShell(
      title: 'Step 3 · Wellness Safety Check',
      actions: [
        TextButton(
          onPressed: () => context.go('/dashboard'),
          child: const Text('Dashboard'),
        ),
      ],
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Fail-Closed Safety Gate Verification',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  color: WellnessTheme.slateDark,
                ),
              ),
              const SizedBox(height: 8),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: WellnessTheme.softTealTint,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      Icons.shield_outlined,
                      color: WellnessTheme.primaryTeal,
                    ),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'Safety-First Rule: Personalized focus and breathing suggestions remain '
                        'locked until you complete this brief check. If you skip this step, our '
                        'deterministic Safety Gate fails closed (BLOCK) until completed.',
                        style: TextStyle(
                          fontSize: 13,
                          color: WellnessTheme.slateDark,
                          height: 1.4,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),
              SwitchListTile.adaptive(
                contentPadding: EdgeInsets.zero,
                value: _hasContraindications,
                activeThumbColor: WellnessTheme.primaryTeal,
                onChanged: (val) =>
                    setState(() => _hasContraindications = val),
                title: const Text(
                  'Breath-Hold or Physical Discomfort Precaution',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: const Text(
                  'Enable if paced/breath-hold breathing causes dizziness or discomfort. '
                  'The Safety Gate will restrict routines to gentle grounding & study hygiene.',
                ),
              ),
              const Divider(height: 24),
              SwitchListTile.adaptive(
                contentPadding: EdgeInsets.zero,
                value: _highRiskFlag,
                activeThumbColor: WellnessTheme.blockRose,
                onChanged: (val) => setState(() => _highRiskFlag = val),
                title: const Text(
                  'I feel overwhelmed or would like immediate human support contacts',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: const Text(
                  'When enabled, automated AI routines pause and verified campus/helpline '
                  'support contacts are prioritized immediately.',
                ),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: _notesController,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Optional Safety Preference Notes',
                  hintText: 'e.g., Prefer seated desk grounding exercises only',
                ),
              ),
              if (_errorText != null) ...[
                const SizedBox(height: 12),
                Text(
                  _errorText!,
                  style: const TextStyle(color: WellnessTheme.blockRose),
                ),
              ],
              const SizedBox(height: 22),
              Wrap(
                spacing: 12,
                runSpacing: 10,
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  TextButton(
                    onPressed: () => context.go('/checkin'),
                    child: const Text('Skip (Preview Fail-Closed Gate)'),
                  ),
                  FilledButton.icon(
                    onPressed: _submitting ? null : _submitSafety,
                    icon: const Icon(Icons.verified_outlined),
                    label: Text(_submitting
                        ? 'Saving Safety Screen...'
                        : 'Save Safety Check & Go to Check-In'),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
