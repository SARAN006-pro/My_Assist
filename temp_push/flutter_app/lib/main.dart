import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'core/theme.dart';
import 'core/constants.dart';
import 'services/api_service.dart';
import 'services/auth_service.dart';
import 'services/sync_service.dart';
import 'screens/home_screen.dart';
import 'screens/chat_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/analytics_screen.dart';
import 'screens/voice_screen.dart';
import 'widgets/assistant_bubble.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize services
  await initServices();

  runApp(const JarvisApp());
}

Future<void> initServices() async {
  // Load shared preferences
  await SharedPreferences.getInstance();

  // Initialize API service
  GetIt.instance.registerLazySingleton<ApiService>(() => ApiService());

  // Initialize auth service
  GetIt.instance.registerLazySingleton<AuthService>(() => AuthService());

  // Initialize sync service
  GetIt.instance.registerLazySingleton<SyncService>(() => SyncService());
}

class JarvisApp extends StatelessWidget {
  const JarvisApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => ThemeProvider()),
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => ChatProvider()),
        ChangeNotifierProvider(create: (_) => VoiceProvider()),
      ],
      child: Consumer<ThemeProvider>(
        builder: (context, themeProvider, _) {
          return MaterialApp(
            title: 'JARVIS',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: themeProvider.isDarkMode ? ThemeMode.dark : ThemeMode.light,
            home: const SplashScreen(),
            routes: {
              '/home': (context) => const HomeScreen(),
              '/chat': (context) => const ChatScreen(),
              '/settings': (context) => const SettingsScreen(),
              '/analytics': (context) => const AnalyticsScreen(),
              '/voice': (context) => const VoiceScreen(),
            },
          );
        },
      ),
    );
  }
}

// Service locator
class GetIt {
  static final GetIt instance = GetIt._();
  GetIt._();
  final Map<Type, dynamic> _singletons = {};

  void registerLazySingleton<T>(T Function() factory) {
    _singletons[T] = factory();
  }

  T call<T>() => _singletons[T] as T;
}
