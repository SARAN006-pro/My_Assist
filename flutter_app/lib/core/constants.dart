class ApiConstants {
  // Production URL — update this if your Railway domain changes
  static const String baseUrl = 'https://my-assist.railway.app/api/v1';
  static const Duration timeout = Duration(seconds: 30);

  // Endpoints
  static const String chat = '/chat/chat';
  static const String stream = '/chat/stream';
  static const String conversations = '/chat/conversations';
  static const String intent = '/chat/intent';
  static const String register = '/auth/register';
  static const String login = '/auth/token';
  static const String me = '/auth/me';
  static const String logout = '/auth/logout';
  static const String sync = '/sync/sync';
  static const String storage = '/storage';
  static const String analyticsStats = '/analytics/stats';
  static const String analyticsDashboard = '/analytics/dashboard';
  static const String voice = '/voice';
  static const String models = '/models';
}

class AppConstants {
  static const String appName = 'JARVIS';
  static const String appVersion = '1.0.0';

  static const String defaultModel = 'llama-3.3-70b-versatile';
  static const double defaultTemperature = 0.7;
  // No max_tokens cap — backend uses model's full output limit (up to 32k)
  static const int? maxTokens = null;

  static const String wakeWord = 'hey jarvis';
  static const int voiceSampleRate = 16000;
  static const int maxFileSize = 100 * 1024 * 1024;

  static const List<String> supportedLanguages = [
    'en-US', 'es-ES', 'fr-FR', 'de-DE',
    'zh-CN', 'ja-JP', 'hi-IN', 'ar-SA',
  ];
}

class Assets {
  static const String iconsPath = 'assets/icons';
  static const String imagesPath = 'assets/images';
  static const String animationsPath = 'assets/animations';
}
