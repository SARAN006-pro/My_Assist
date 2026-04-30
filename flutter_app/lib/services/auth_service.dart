import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api_service.dart';
import '../models/models.dart';

class AuthService extends ChangeNotifier {
  static const _tokenKey = 'auth_token';
  static const _userIdKey = 'user_id';
  static const _userEmailKey = 'user_email';
  static const _userNameKey = 'user_name';

  final ApiService _api;

  String? _token;
  User? _user;

  AuthService(this._api);

  bool get isAuthenticated => _token != null;
  String? get token => _token;
  User? get user => _user;

  /// Load persisted session on app start
  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _token = prefs.getString(_tokenKey);
    final id = prefs.getString(_userIdKey);
    final email = prefs.getString(_userEmailKey);
    final name = prefs.getString(_userNameKey);

    if (_token != null && id != null) {
      _api.setAuthToken(_token);
      _user = User(id: id, email: email ?? '', name: name ?? '');
      notifyListeners();
    }
  }

  Future<void> register(String name, String email, String password) async {
    final data = await _api.register(name, email, password);
    await _saveSession(data);
  }

  Future<void> login(String email, String password) async {
    final data = await _api.login(email, password);
    await _saveSession(data);
  }

  Future<void> logout() async {
    _token = null;
    _user = null;
    _api.setAuthToken(null);

    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userIdKey);
    await prefs.remove(_userEmailKey);
    await prefs.remove(_userNameKey);

    notifyListeners();
  }

  Future<void> _saveSession(Map<String, dynamic> data) async {
    _token = data['access_token'] as String;
    final userData = data['user'] as Map<String, dynamic>;
    _user = User.fromJson(userData);
    _api.setAuthToken(_token);

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, _token!);
    await prefs.setString(_userIdKey, _user!.id);
    await prefs.setString(_userEmailKey, _user!.email);
    await prefs.setString(_userNameKey, _user!.name);

    notifyListeners();
  }
}
