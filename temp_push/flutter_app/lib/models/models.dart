// Message model for chat
class Message {
  final String id;
  final String role; // user, assistant, system
  final String content;
  final DateTime timestamp;
  final Map<String, dynamic>? metadata;

  Message({
    required this.id,
    required this.role,
    required this.content,
    required this.timestamp,
    this.metadata,
  });

  factory Message.fromJson(Map<String, dynamic> json) {
    return Message(
      id: json['id'] ?? '',
      role: json['role'] ?? 'user',
      content: json['content'] ?? '',
      timestamp: DateTime.tryParse(json['timestamp'] ?? '') ?? DateTime.now(),
      metadata: json['metadata'],
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'role': role,
    'content': content,
    'timestamp': timestamp.toIso8601String(),
    'metadata': metadata,
  };
}

// Conversation model
class Conversation {
  final String id;
  final String title;
  final DateTime createdAt;
  final DateTime updatedAt;
  final List<Message> messages;
  final bool isArchived;

  Conversation({
    required this.id,
    required this.title,
    required this.createdAt,
    required this.updatedAt,
    this.messages = const [],
    this.isArchived = false,
  });

  factory Conversation.fromJson(Map<String, dynamic> json) {
    return Conversation(
      id: json['id'] ?? '',
      title: json['title'] ?? 'New Chat',
      createdAt: DateTime.tryParse(json['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: DateTime.tryParse(json['updated_at'] ?? '') ?? DateTime.now(),
      messages: (json['messages'] as List<dynamic>?)
          ?.map((m) => Message.fromJson(m))
          .toList() ?? [],
      isArchived: json['is_archived'] ?? false,
    );
  }
}

// User model
class User {
  final String id;
  final String email;
  final String name;
  final Map<String, dynamic> preferences;

  User({
    required this.id,
    required this.email,
    required this.name,
    this.preferences = const {},
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] ?? '',
      email: json['email'] ?? '',
      name: json['name'] ?? '',
      preferences: json['preferences'] ?? {},
    );
  }
}

// Intent classification
class Intent {
  final String type;
  final double confidence;
  final Map<String, dynamic> entities;
  final List<String> suggestedActions;

  Intent({
    required this.type,
    required this.confidence,
    this.entities = const {},
    this.suggestedActions = const [],
  });

  factory Intent.fromJson(Map<String, dynamic> json) {
    return Intent(
      type: json['intent'] ?? 'unknown',
      confidence: (json['confidence'] ?? 0.0).toDouble(),
      entities: json['entities'] ?? {},
      suggestedActions: List<String>.from(json['suggested_actions'] ?? []),
    );
  }
}

// Analytics models
class UsageStats {
  final int totalConversations;
  final int totalMessages;
  final int totalTokens;
  final double totalCost;

  UsageStats({
    required this.totalConversations,
    required this.totalMessages,
    required this.totalTokens,
    required this.totalCost,
  });

  factory UsageStats.fromJson(Map<String, dynamic> json) {
    return UsageStats(
      totalConversations: json['total_conversations'] ?? 0,
      totalMessages: json['total_messages'] ?? 0,
      totalTokens: json['total_tokens'] ?? 0,
      totalCost: (json['total_cost'] ?? 0.0).toDouble(),
    );
  }
}
