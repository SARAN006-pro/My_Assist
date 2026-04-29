import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/constants.dart';

class ApiService {
  String? _authToken;

  void setAuthToken(String token) {
    _authToken = token;
  }

  Map<String, String> get _headers {
    final headers = {
      'Content-Type': 'application/json',
    };
    if (_authToken != null) {
      headers['Authorization'] = 'Bearer $_authToken';
    }
    return headers;
  }

  Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> body,
  ) async {
    final response = await http.post(
      Uri.parse('${ApiConstants.baseUrl}$endpoint'),
      headers: _headers,
      body: jsonEncode(body),
    ).timeout(ApiConstants.timeout);

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw ApiException(response.statusCode, response.body);
    }
  }

  Future<Map<String, dynamic>> get(String endpoint) async {
    final response = await http.get(
      Uri.parse('${ApiConstants.baseUrl}$endpoint'),
      headers: _headers,
    ).timeout(ApiConstants.timeout);

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw ApiException(response.statusCode, response.body);
    }
  }

  Future<List<dynamic>> getList(String endpoint) async {
    final response = await http.get(
      Uri.parse('${ApiConstants.baseUrl}$endpoint'),
      headers: _headers,
    ).timeout(ApiConstants.timeout);

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw ApiException(response.statusCode, response.body);
    }
  }

  Stream<String> streamChat(List<Map<String, String>> messages) async* {
    final response = await http.post(
      Uri.parse('${ApiConstants.baseUrl}${ApiConstants.stream}'),
      headers: _headers,
      body: jsonEncode({'messages': messages, 'stream': true}),
    ).timeout(const Duration(minutes: 5));

    if (response.statusCode == 200) {
      final stream = response.stream.transform(utf8.decoder);
      await for (final chunk in stream) {
        if (chunk.startsWith('data: ')) {
          final data = chunk.substring(6);
          if (data != '[DONE]') {
            yield data;
          }
        }
      }
    } else {
      throw ApiException(response.statusCode, response.body);
    }
  }
}

class ApiException implements Exception {
  final int statusCode;
  final String message;

  ApiException(this.statusCode, this.message);

  @override
  String toString() => 'ApiException($statusCode): $message';
}
