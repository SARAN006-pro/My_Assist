class ApiConstants {
  static const String baseUrl = 'http://localhost:8000/api/v1';
  static const Duration timeout = Duration(seconds: 30);

  // Endpoints
  static const String chat = '/chat';
  static const String intent = '/intent';
  static const String stream = '/stream';
  static const String conversations = '/conversations';
  static const String auth = '/auth';
  static const String sync = '/sync';
  static const String storage = '/storage';
  static const String analytics = '/analytics';
  static const String voice = '/voice';
}

class AppConstants {
  static const String appName = 'JARVIS';
  static const String appVersion = '1.0.0';

  // Model settings
  static const String defaultModel = 'llama-3.1-8b-instant';
  static const double defaultTemperature = 0.7;
  static const int maxTokens = 4096;

  // Voice settings
  static const String wakeWord = 'hey jarvis';
  static const int voiceSampleRate = 16000;

  // Storage
  static const int maxFileSize = 100 * 1024 * 1024; // 100MB
  static const List<String> supportedLanguages = [
    'en-US',
    'es-ES',
    'fr-FR',
    'de-DE',
    'zh-CN',
    'ja-JP',
    'hi-IN',
    'ar-SA',
  ];
}

class Assets {
  static const String iconsPath = 'assets/icons';
  static const String imagesPath = 'assets/images';
  static const String animationsPath = 'assets/animations';
}
