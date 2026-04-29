class ApiConstants {
  static const String defaultBaseUrl = 'http://localhost:8000';
  static const String apiVersion = '/api/v1';

  // Auth endpoints
  static const String login = '$apiVersion/auth/token';
  static const String register = '$apiVersion/auth/register';
  static const String me = '$apiVersion/auth/me';

  // Chat endpoints
  static const String chat = '$apiVersion/chat/chat';
  static const String chatStream = '$apiVersion/chat/stream';
  static const String conversations = '$apiVersion/chat/conversations';

  // Models
  static const String models = '$apiVersion/models';
}

class AppColors {
  static const int primaryValue = 0xFF6B46FF;
  static const int surfaceValue = 0xFF1A1A2E;
  static const int backgroundValue = 0xFF0F0F1A;
  static const int userBubbleValue = 0xFF6B46FF;
  static const int jarvisBubbleValue = 0xFF2D2D44;
  static const int textPrimaryValue = 0xFFFFFFFF;
  static const int textSecondaryValue = 0xFFB0B0B0;
}
