import 'package:flutter/material.dart';
import '../../core/constants.dart';

class InputBar extends StatefulWidget {
  final Function(String) onSend;
  final bool isLoading;

  const InputBar({super.key, required this.onSend, this.isLoading = false});

  @override
  State<InputBar> createState() => _InputBarState();
}

class _InputBarState extends State<InputBar> {
  final _controller = TextEditingController();

  void _submit() {
    final text = _controller.text.trim();
    if (text.isNotEmpty && !widget.isLoading) {
      widget.onSend(text);
      _controller.clear();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      color: Color(AppColors.surfaceValue),
      child: SafeArea(
        child: Row(
          children: [
            Expanded(
              child: TextField(
                controller: _controller,
                enabled: !widget.isLoading,
                decoration: InputDecoration(
                  hintText: 'Message JARVIS...',
                  hintStyle: TextStyle(color: Color(AppColors.textSecondaryValue)),
                  filled: true,
                  fillColor: Color(AppColors.backgroundValue),
                ),
                style: TextStyle(color: Color(AppColors.textPrimaryValue)),
                onSubmitted: (_) => _submit(),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              onPressed: widget.isLoading ? null : _submit,
              icon: widget.isLoading
                  ? const SizedBox(
                      width: 24,
                      height: 24,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Icon(Icons.send, color: Color(AppColors.primaryValue)),
            ),
          ],
        ),
      ),
    );
  }
}
