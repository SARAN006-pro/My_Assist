import 'package:flutter/foundation.dart';

class SyncService {
  bool _isEnabled = true;
  DateTime? _lastSync;

  bool get isEnabled => _isEnabled;
  DateTime? get lastSync => _lastSync;

  Future<void> sync() async {
    if (!_isEnabled) return;

    // Sync with Supabase
    // This would handle conflict resolution, etc.
    _lastSync = DateTime.now();
  }

  Future<void> enableSync() async {
    _isEnabled = true;
    await sync();
  }

  Future<void> disableSync() async {
    _isEnabled = false;
  }
}
