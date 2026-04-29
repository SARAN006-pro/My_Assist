import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../data/api/api_client.dart';
import '../../data/repositories/repositories.dart';
import '../../data/models/models.dart';

final sharedPrefsProvider = Provider<SharedPreferencesAsync>((ref) {
  return SharedPreferencesAsync();
});

final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient();
});

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return AuthRepository(ref.watch(apiClientProvider));
});

final chatRepositoryProvider = Provider<ChatRepository>((ref) {
  return ChatRepository(ref.watch(apiClientProvider));
});

final baseUrlProvider = StateProvider<String>((ref) {
  return 'http://localhost:8000';
});

final selectedModelProvider = StateProvider<String>((ref) {
  return 'llama-3.1-8b-instant';
});

class ChatState {
  final List<Message> messages;
  final bool isLoading;
  final String? error;
  final String? conversationId;

  ChatState({
    this.messages = const [],
    this.isLoading = false,
    this.error,
    this.conversationId,
  });

  ChatState copyWith({
    List<Message>? messages,
    bool? isLoading,
    String? error,
    String? conversationId,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      isLoading: isLoading ?? this.isLoading,
      error: error,
      conversationId: conversationId ?? this.conversationId,
    );
  }
}

class ChatNotifier extends StateNotifier<ChatState> {
  final ChatRepository _repository;
  final Ref _ref;

  ChatNotifier(this._repository, this._ref) : super(ChatState());

  Future<void> sendMessage(String content) async {
    final userMessage = Message(role: 'user', content: content);
    final updatedMessages = [...state.messages, userMessage];

    state = state.copyWith(messages: updatedMessages, isLoading: true, error: null);

    try {
      final selectedModel = _ref.read(selectedModelProvider);
      final response = await _repository.sendMessage(
        updatedMessages,
        model: selectedModel,
      );

      final assistantMessage = response.message;
      state = state.copyWith(
        messages: [...state.messages, assistantMessage],
        isLoading: false,
        conversationId: response.conversationId,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  void clearMessages() {
    state = ChatState();
  }
}

final chatProvider = StateNotifierProvider<ChatNotifier, ChatState>((ref) {
  return ChatNotifier(ref.watch(chatRepositoryProvider), ref);
});

final modelsProvider = FutureProvider<List<ModelInfo>>((ref) async {
  final repository = ref.watch(chatRepositoryProvider);
  return repository.getModels();
});
