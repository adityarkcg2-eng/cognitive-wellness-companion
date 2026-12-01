import 'package:material_ui/material_ui.dart';

import '../core/theme.dart';

class WellnessShell extends StatelessWidget {
  final String title;
  final List<Widget>? actions;
  final Widget child;
  final Widget? leading;

  const WellnessShell({
    super.key,
    required this.title,
    required this.child,
    this.actions,
    this.leading,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: leading,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: WellnessTheme.softTealTint,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(
                Icons.spa_outlined,
                color: WellnessTheme.primaryTeal,
                size: 20,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                title,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        actions: actions,
      ),
      body: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 820),
                  child: child,
                ),
              ),
            ),
          ),
          const NonDiagnosticFooter(),
        ],
      ),
    );
  }
}

class NonDiagnosticFooter extends StatelessWidget {
  const NonDiagnosticFooter({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      decoration: const BoxDecoration(
        color: WellnessTheme.cardSurface,
        border: Border(top: BorderSide(color: WellnessTheme.borderSoft)),
      ),
      child: const Text(
        'Non-Diagnostic Notice: Student cognitive focus & wellness self-management companion only. '
        'Not a medical diagnosis, clinical assessment, or treatment tool.',
        textAlign: TextAlign.center,
        style: TextStyle(
          fontSize: 12,
          color: WellnessTheme.slateMuted,
        ),
      ),
    );
  }
}
