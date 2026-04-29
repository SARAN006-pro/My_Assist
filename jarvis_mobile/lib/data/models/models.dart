class User {
  final String id;
  final String email;
  final String name;

  User({required this.id, required this.email, required this.name});

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] ?? '',
      email: json['email'] ?? '',
      name: json['name'] ?? '',
    );
  }
}

class Message {
  final String role;
  final String content;
  final DateTime? timestamp;

  Message({required this.role, required this.content, this.timestamp});

  factory Message.fromJson(Map<String, dynamic> json) {
    return Message(
      role: json['role'] ?? 'user',
      content: json['content'] ?? '',
      timestamp: json['timestamp'] != null ? DateTime.parse(json['timestamp']) : null,
    );
  }

  Map<String, dynamic> toJson() => {'role': role, 'content': content};
}

class Conversation {
  final String id;
  final String title;
  final DateTime createdAt;
  final List<Message> messages;

  Conversation({
    required this.id,
    required this.title,
    required this.createdAt,
    this.messages = const [],
  });

  factory Conversation.fromJson(Map<String, dynamic> json) {
    return Conversation(
      id: json['id'] ?? '',
      title: json['title'] ?? 'New Conversation',
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'])
          : DateTime.now(),
      messages: json['messages'] != null
          ? (json['messages'] as List).map((m) => Message.fromJson(m)).toList()
          : [],
    );
  }
}

class ChatResponse {
  final String id;
  final String conversationId;
  final Message message;
  final double? confidence;

  ChatResponse({
    required this.id,
    required this.conversationId,
    required this.message,
    this.confidence,
  });

  factory ChatResponse.fromJson(Map<String, dynamic> json) {
    return ChatResponse(
      id: json['id'] ?? '',
      conversationId: json['conversation_id'] ?? '',
      message: Message.fromJson(json['message'] ?? {}),
      confidence: json['confidence']?.toDouble(),
    );
  }
}

class ModelInfo {
  final String id;
  final String provider;
  final String speed;
  final String cost;

  ModelInfo({
    required this.id,
    required this.provider,
    required this.speed,
    required this.cost,
  });

  factory ModelInfo.fromJson(Map<String, dynamic> json) {
    return ModelInfo(
      id: json['id'] ?? '',
      provider: json['provider'] ?? '',
      speed: json['speed'] ?? '',
      cost: json['cost'] ?? '',
    );
  }
}

class AuthToken {
  final String accessToken;
  final String tokenType;

  AuthToken({required this.accessToken, this.tokenType = 'bearer'});

  factory AuthToken.fromJson(Map<String, dynamic> json) {
    return AuthToken(
      accessToken: json['access_token'] ?? '',
      tokenType: json['token_type'] ?? 'bearer',
    );
  }
}
