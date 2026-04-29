import 'package:dio/dio.dart';
import '../api/api_client.dart';
import '../models/models.dart';
import '../../core/constants.dart';
import '../../core/utils.dart';

class AuthRepository {
  final ApiClient _client;

  AuthRepository(this._client);

  Future<AuthToken> login(String email, String password) async {
    try {
      final response = await _client.post(
        ApiConstants.login,
        data: FormData.fromMap({'username': email, 'password': password}),
      );
      final token = AuthToken.fromJson(response.data);
      await _client.saveToken(token.accessToken);
      return token;
    } on DioException catch (e) {
      if (e.response?.statusCode == 401) {
        throw AuthException('Invalid email or password');
      }
      throw ApiException('Login failed: ${e.message}', e.response?.statusCode);
    }
  }

  Future<AuthToken> register(String email, String password, String name) async {
    try {
      final response = await _client.post(
        ApiConstants.register,
        data: {'email': email, 'password': password, 'name': name},
      );
      return AuthToken.fromJson(response.data);
    } on DioException catch (e) {
      throw ApiException('Registration failed: ${e.message}', e.response?.statusCode);
    }
  }

  Future<User> getCurrentUser() async {
    try {
      final response = await _client.get(ApiConstants.me);
      return User.fromJson(response.data);
    } on DioException catch (e) {
      throw ApiException('Failed to get user: ${e.message}', e.response?.statusCode);
    }
  }

  Future<void> logout() async {
    await _client.deleteToken();
  }
}

class ChatRepository {
  final ApiClient _client;

  ChatRepository(this._client);

  Future<ChatResponse> sendMessage(List<Message> messages, {String? model}) async {
    try {
      final response = await _client.post(
        ApiConstants.chat,
        data: {
          'messages': messages.map((m) => m.toJson()).toList(),
          'model': model ?? 'llama-3.1-8b-instant',
        },
      );
      return ChatResponse.fromJson(response.data);
    } on DioException catch (e) {
      throw ApiException('Failed to send message: ${e.message}', e.response?.statusCode);
    }
  }

  Stream<String> streamMessage(List<Message> messages, {String? model}) {
    return _client.streamPost(
      ApiConstants.chatStream,
      {
        'messages': messages.map((m) => m.toJson()).toList(),
        'model': model ?? 'llama-3.1-8b-instant',
        'stream': true,
      },
    );
  }

  Future<List<Conversation>> getConversations() async {
    try {
      final response = await _client.get(ApiConstants.conversations);
      return (response.data as List)
          .map((json) => Conversation.fromJson(json))
          .toList();
    } on DioException catch (e) {
      throw ApiException('Failed to get conversations: ${e.message}', e.response?.statusCode);
    }
  }

  Future<List<ModelInfo>> getModels() async {
    try {
      final response = await _client.get(ApiConstants.models);
      return (response.data as List)
          .map((json) => ModelInfo.fromJson(json))
          .toList();
    } on DioException catch (e) {
      throw ApiException('Failed to get models: ${e.message}', e.response?.statusCode);
    }
  }
}
