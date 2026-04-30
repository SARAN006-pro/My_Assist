import 'package:flutter/foundation.dart';
import '../models/models.dart';
import '../services/api_service.dart';

class ChatProvider extends ChangeNotifier {
  final ApiService _api;

  ChatProvider(this._api);

  final List<Message> _messages = [];
  List<Message> get messages => List.unmodifiable(_messages);

  String? _conversationId;
  String? get conversationId => _conversationId;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _error;
  String? get error => _error;

  List<Conversation> _conversations = [];
  List<Conversation> get conversations => List.unmodifiable(_conversations);

  /// Send a message and append both user + assistant messages
  Future<void> sendMessage(String content) async {
    _error = null;

    // Add user message immediately
    final userMsg = Message(
      id: DateTime.now().millisecondsSinceEpoch.toString(),
      role: 'user',
      content: content,
      timestamp: DateTime.now(),
    );
    _messages.add(userMsg);
    _isLoading = true;
    notifyListeners();

    try {
      final apiMessages = _messages
          .map((m) => {'role': m.role, 'content': m.content})
          .toList();

      final response = await _api.sendMessage(
        messages: apiMessages,
        conversationId: _conversationId,
      );

      _conversationId = response['conversation_id'] as String?;

      final msgData = response['message'] as Map<String, dynamic>;
      final assistantMsg = Message(
        id: response['id'] as String? ??
            DateTime.now().millisecondsSinceEpoch.toString(),
        role: 'assistant',
        content: msgData['content'] as String? ?? '',
        timestamp: DateTime.now(),
      );
      _messages.add(assistantMsg);
    } on ApiException catch (e) {
      _error = e.message;
      // Remove the user message on failure so user can retry
      _messages.removeLast();
    } catch (e) {
      _error = e.toString();
      _messages.removeLast();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void startNewConversation() {
    _messages.clear();
    _conversationId = null;
    _error = null;
    notifyListeners();
  }

  Future<void> loadConversations() async {
    try {
      final data = await _api.getConversations();
      final list = data['conversations'] as List<dynamic>? ?? [];
      _conversations = list
          .map((c) => Conversation.fromJson(c as Map<String, dynamic>))
          .toList();
      notifyListeners();
    } catch (_) {}
  }

  Future<void> loadConversation(String id) async {
    try {
      final data = await _api.getConversation(id);
      _conversationId = id;
      _messages.clear();
      final msgs = data['messages'] as List<dynamic>? ?? [];
      for (final m in msgs) {
        _messages.add(Message.fromJson(m as Map<String, dynamic>));
      }
      notifyListeners();
    } catch (_) {}
  }

  Future<void> deleteConversation(String id) async {
    await _api.deleteConversation(id);
    _conversations.removeWhere((c) => c.id == id);
    if (_conversationId == id) startNewConversation();
    notifyListeners();
  }
}
