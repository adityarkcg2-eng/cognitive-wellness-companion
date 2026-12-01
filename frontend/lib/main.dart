import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/theme.dart';
import 'router/app_router.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: CognitiveWellnessApp()));
}

class CognitiveWellnessApp extends ConsumerWidget {
  const CognitiveWellnessApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(appRouterProvider);

    return MaterialApp.router(
      title: 'Cognitive Focus & Wellness Companion',
      debugShowCheckedModeBanner: false,
      theme: WellnessTheme.lightTheme,
      routerConfig: router,
    );
  }
}
