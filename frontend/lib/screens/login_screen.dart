import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../providers/wellness_providers.dart';
import '../widgets/wellness_shell.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _loading = false;
  String? _statusMessage;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _handleDemoLogin() async {
    setState(() {
      _loading = true;
      _statusMessage = null;
    });
    try {
      await ref.read(authSessionProvider.notifier).continueAsDemoStudent();
      if (!mounted) return;
      context.go('/onboarding');
    } catch (e) {
      setState(() => _statusMessage = 'Unable to start demo session: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _handleEmailShellSubmit() {
    final email = _emailController.text.trim();
    if (email.isEmpty || _passwordController.text.isEmpty) {
      setState(() {
        _statusMessage =
            'Enter email & password or use "Continue as Demo Student" while USE_MOCK_AUTH=true.';
      });
      return;
    }
    setState(() {
      _statusMessage =
          'Firebase client keys are not configured in mock mode. Use "Continue as Demo Student" to test with demo_student_001.';
    });
  }

  @override
  Widget build(BuildContext context) {
    return WellnessShell(
      title: 'Cognitive Focus & Wellness Companion',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: WellnessTheme.softTealTint,
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: const Text(
                      'Succeed International LLC × HITAM',
                      style: TextStyle(
                        color: WellnessTheme.primaryTeal,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'Welcome to Your Study Focus & Wellness Space',
                    style: TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w700,
                      color: WellnessTheme.slateDark,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Track daily sleep hygiene, energy, study focus, and tension patterns in 30 seconds—and receive safety-screened focus routines.',
                    style: TextStyle(
                      fontSize: 15,
                      color: WellnessTheme.slateMuted,
                      height: 1.45,
                    ),
                  ),
                  const SizedBox(height: 24),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: _loading ? null : _handleDemoLogin,
                      icon: const Icon(Icons.bolt_rounded),
                      label: Text(
                        _loading
                            ? 'Starting Demo Session...'
                            : 'Continue as Demo Student (demo_student_001)',
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Center(
                    child: Text(
                      'Local dev mode (USE_MOCK_AUTH=true) — connects directly to http://localhost:8000/api/v1',
                      style: TextStyle(
                        fontSize: 12,
                        color: WellnessTheme.slateMuted,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Student Sign-In (Firebase Auth Ready)',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: WellnessTheme.slateDark,
                    ),
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'Campus Email',
                      hintText: 'student@hitam.edu.in',
                      prefixIcon: Icon(Icons.email_outlined),
                    ),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _passwordController,
                    obscureText: true,
                    decoration: const InputDecoration(
                      labelText: 'Password',
                      prefixIcon: Icon(Icons.lock_outline),
                    ),
                  ),
                  const SizedBox(height: 16),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      onPressed: _handleEmailShellSubmit,
                      child: const Text('Sign In with Campus Account'),
                    ),
                  ),
                  if (_statusMessage != null) ...[
                    const SizedBox(height: 12),
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: WellnessTheme.cautionBg,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        _statusMessage!,
                        style: const TextStyle(
                          color: WellnessTheme.cautionAmber,
                          fontSize: 13,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
