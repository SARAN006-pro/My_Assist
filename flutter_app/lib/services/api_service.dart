import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/constants.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;
  ApiException(this.statusCode, String body)
      : message = _parseError(body);

  static String _parseError(String body) {
    try {
      final json = jsonDecode(body);
      return json['detail'] ?? body;
    } catch (_) {
      return body;
    }
  }

  @override
  String toString() => 'ApiException($statusCode): $message';
}

class ApiService {
  String? _authToken;

  void setAuthToken(String? token) => _authToken = token;
  bool get hasToken => _authToken != null;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (_authToken != null) 'Authorization': 'Bearer $_authToken',
      };

  // ── Generic HTTP ──────────────────────────────────────────────────────────

  Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> body,
  ) async {
    final response = await http
        .post(
          Uri.parse('${ApiConstants.baseUrl}$endpoint'),
          headers: _headers,
          body: jsonEncode(body),
        )
        .timeout(ApiConstants.timeout);

    return _handleResponse(response);
  }

  Future<Map<String, dynamic>> get(String endpoint) async {
    final response = await http
        .get(
          Uri.parse('${ApiConstants.baseUrl}$endpoint'),
          headers: _headers,
        )
        .timeout(ApiConstants.timeout);

    return _handleResponse(response);
  }

  Future<Map<String, dynamic>> delete(String endpoint) async {
    final response = await http
        .delete(
          Uri.parse('${ApiConstants.baseUrl}$endpoint'),
          headers: _headers,
        )
        .timeout(ApiConstants.timeout);

    return _handleResponse(response);
  }

  Map<String, dynamic> _handleResponse(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return {};
      return jsonDecode(response.body) as Map<String, dynamic>;
    }
    throw ApiException(response.statusCode, response.body);
  }

  // ── Auth ──────────────────────────────────────────────────────────────────

  Future<Map<String, dynamic>> register(
      String name, String email, String password) async {
    return post(ApiConstants.register, {
      'name': name,
      'email': email,
      'password': password,
    });
  }

  /// Login uses form-encoded body (OAuth2 spec)
  Future<Map<String, dynamic>> login(String email, String password) async {
    final response = await http
        .post(
          Uri.parse('${ApiConstants.baseUrl}${ApiConstants.login}'),
          headers: {'Content-Type': 'application/x-www-form-urlencoded'},
          body: 'username=${Uri.encodeComponent(email)}&password=${Uri.encodeComponent(password)}',
        )
        .timeout(ApiConstants.timeout);

    return _handleResponse(response);
  }

  Future<Map<String, dynamic>> getMe() => get(ApiConstants.me);

  // ── Chat ──────────────────────────────────────────────────────────────────

  Future<Map<String, dynamic>> sendMessage({
    required List<Map<String, String>> messages,
    String? conversationId,
    String model = AppConstants.defaultModel,
    double temperature = AppConstants.defaultTemperature,
    int? maxTokens, // null = no cap, use model's full output limit
  }) async {
    return post(ApiConstants.chat, {
      'messages': messages,
      if (conversationId != null) 'conversation_id': conversationId,
      'model': model,
      'temperature': temperature,
      // only send max_tokens if explicitly set
      if (maxTokens != null) 'max_tokens': maxTokens,
    });
  }

  Future<Map<String, dynamic>> getConversations({int limit = 50}) =>
      get('${ApiConstants.conversations}?limit=$limit');

  Future<Map<String, dynamic>> getConversation(String id) =>
      get('${ApiConstants.conversations}/$id');

  Future<void> deleteConversation(String id) =>
      delete('${ApiConstants.conversations}/$id');

  // ── Analytics ─────────────────────────────────────────────────────────────

  Future<Map<String, dynamic>> getAnalyticsDashboard() =>
      get(ApiConstants.analyticsDashboard);

  Future<Map<String, dynamic>> getAnalyticsStats({int days = 7}) =>
      get('${ApiConstants.analyticsStats}?days=$days');
}
