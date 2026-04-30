import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import 'core/theme.dart';
import 'services/api_service.dart';
import 'services/auth_service.dart';
import 'services/sync_service.dart';
import 'providers/auth_provider.dart';
import 'providers/chat_provider.dart';
import 'screens/splash_screen.dart';
import 'screens/home_screen.dart';
import 'screens/chat_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/analytics_screen.dart';
import 'screens/voice_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
  ));

  // Create shared service instances
  final apiService = ApiService();
  final authService = AuthService(apiService);
  await authService.init(); // restore saved session

  runApp(JarvisApp(apiService: apiService, authService: authService));
}

class JarvisApp extends StatelessWidget {
  final ApiService apiService;
  final AuthService authService;

  const JarvisApp({
    super.key,
    required this.apiService,
    required this.authService,
  });

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => ThemeProvider()),
        ChangeNotifierProvider.value(value: authService),
        ChangeNotifierProvider(
          create: (_) => ChatProvider(apiService),
        ),
        Provider.value(value: SyncService()),
      ],
      child: Consumer<ThemeProvider>(
        builder: (context, themeProvider, _) {
          return MaterialApp(
            title: 'JARVIS',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode:
                themeProvider.isDarkMode ? ThemeMode.dark : ThemeMode.light,
            home: const SplashScreen(),
            routes: {
              '/home': (_) => const HomeScreen(),
              '/chat': (_) => const ChatScreen(),
              '/settings': (_) => const SettingsScreen(),
              '/analytics': (_) => const AnalyticsScreen(),
              '/voice': (_) => const VoiceScreen(),
            },
          );
        },
      ),
    );
  }
}
