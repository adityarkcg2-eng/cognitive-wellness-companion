import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController(text: 'Demo Student');
  final _emailController =
      TextEditingController(text: 'demo_student_001@hitam.edu.in');
  final _consentRefController =
      TextEditingController(text: 'GFORM-2026-HITAM-001');

  String _selectedBranch = 'CSE';
  String _selectedYear = '3rd Year';
  bool _submitting = false;
  String? _errorText;

  static const _branches = [
    'CSE',
    'CSE (AI & ML)',
    'CSE (Data Science)',
    'ECE',
    'EEE',
    'Mechanical',
    'Civil',
  ];

  static const _years = [
    '1st Year',
    '2nd Year',
    '3rd Year',
    '4th Year',
  ];

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _consentRefController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _submitting = true;
      _errorText = null;
    });

    try {
      final api = ref.read(apiClientProvider);
      final cache = ref.read(localCacheProvider);

      await api.submitOnboarding(
        fullName: _nameController.text.trim(),
        email: _emailController.text.trim(),
        consentRefId: _consentRefController.text.trim(),
      );
      await cache.saveAcademicMeta(
        branch: _selectedBranch,
        academicYear: _selectedYear,
      );

      if (!mounted) return;
      context.go('/baseline');
    } catch (e) {
      setState(() {
        _errorText =
            'Could not save onboarding profile. Verify the FastAPI server is running on port 8000. ($e)';
      });
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return WellnessShell(
      title: 'Step 1 · Onboarding & Consent Reference',
      actions: [
        TextButton(
          onPressed: () => context.go('/dashboard'),
          child: const Text('Dashboard'),
        ),
      ],
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Student Profile & Consent Reference',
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
                        Icons.verified_user_outlined,
                        color: WellnessTheme.primaryTeal,
                      ),
                      SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Privacy-by-Design: Full consent forms remain external in Google Forms. '
                          'Only your external Consent Reference ID is stored in our database.',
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
                TextFormField(
                  controller: _nameController,
                  decoration: const InputDecoration(
                    labelText: 'Full Name',
                    prefixIcon: Icon(Icons.person_outline),
                  ),
                  validator: (val) => (val == null || val.trim().length < 2)
                      ? 'Please enter at least 2 characters.'
                      : null,
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _emailController,
                  decoration: const InputDecoration(
                    labelText: 'Student Email (Optional)',
                    prefixIcon: Icon(Icons.email_outlined),
                  ),
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _selectedBranch,
                        decoration: const InputDecoration(
                          labelText: 'Branch / Department',
                        ),
                        items: _branches
                            .map((b) =>
                                DropdownMenuItem(value: b, child: Text(b)))
                            .toList(),
                        onChanged: (val) {
                          if (val != null) setState(() => _selectedBranch = val);
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _selectedYear,
                        decoration: const InputDecoration(
                          labelText: 'Academic Year',
                        ),
                        items: _years
                            .map((y) =>
                                DropdownMenuItem(value: y, child: Text(y)))
                            .toList(),
                        onChanged: (val) {
                          if (val != null) setState(() => _selectedYear = val);
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _consentRefController,
                  decoration: const InputDecoration(
                    labelText: 'External Google Form Consent Reference ID',
                    hintText: 'e.g. GFORM-2026-HITAM-001',
                    prefixIcon: Icon(Icons.qr_code_2_outlined),
                  ),
                  validator: (val) {
                    if (val == null || val.trim().length < 4) {
                      return 'Enter a valid external consent reference ID (min 4 chars).';
                    }
                    if (val.trim().contains(' ')) {
                      return 'Reference ID should not contain spaces.';
                    }
                    return null;
                  },
                ),
                if (_errorText != null) ...[
                  const SizedBox(height: 14),
                  Text(
                    _errorText!,
                    style: const TextStyle(color: WellnessTheme.blockRose),
                  ),
                ],
                const SizedBox(height: 22),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    TextButton(
                      onPressed: () => context.go('/baseline'),
                      child: const Text('Skip to Baseline'),
                    ),
                    FilledButton.icon(
                      onPressed: _submitting ? null : _submit,
                      icon: const Icon(Icons.arrow_forward),
                      label: Text(_submitting
                          ? 'Saving...'
                          : 'Save & Continue to Baseline'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
