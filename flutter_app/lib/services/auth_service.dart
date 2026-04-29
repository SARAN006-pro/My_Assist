import 'package:shared_preferences/shared_preferences.dart';

class AuthService {
  static const String _tokenKey = 'auth_token';
  static const String _userIdKey = 'user_id';
  static const String _userEmailKey = 'user_email';

  String? _token;
  String? _userId;
  String? _userEmail;

  bool get isAuthenticated => _token != null;
  String? get token => _token;
  String? get userId => _userId;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _token = prefs.getString(_tokenKey);
    _userId = prefs.getString(_userIdKey);
    _userEmail = prefs.getString(_userEmailKey);
  }

  Future<void> login(String email, String password) async {
    // Call API to login
    // For now, simulate success
    _token = 'mock_token_${DateTime.now().millisecondsSinceEpoch}';
    _userId = 'user_123';
    _userEmail = email;

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, _token!);
    await prefs.setString(_userIdKey, _userId!);
    await prefs.setString(_userEmailKey, _userEmail!);
  }

  Future<void> register(String name, String email, String password) async {
    // Call API to register
    _token = 'mock_token_${DateTime.now().millisecondsSinceEpoch}';
    _userId = 'user_123';
    _userEmail = email;

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, _token!);
    await prefs.setString(_userIdKey, _userId!);
    await prefs.setString(_userEmailKey, _userEmail!);
  }

  Future<void> logout() async {
    _token = null;
    _userId = null;
    _userEmail = null;

    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userIdKey);
    await prefs.remove(_userEmailKey);
  }
}

class AuthProvider extends ChangeNotifier {
  final AuthService _authService = AuthService();
  bool _isLoading = false;

  bool get isAuthenticated => _authService.isAuthenticated;
  bool get isLoading => _isLoading;

  Future<void> init() async {
    await _authService.init();
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    _isLoading = true;
    notifyListeners();

    await _authService.login(email, password);

    _isLoading = false;
    notifyListeners();
  }

  Future<void> logout() async {
    await _authService.logout();
    notifyListeners();
  }
}

import 'package:flutter/foundation.dart';
