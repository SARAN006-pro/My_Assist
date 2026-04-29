import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:jarvis_mobile/main.dart';

void main() {
  testWidgets('JARVIS app smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const ProviderScope(child: JarvisApp()));
    await tester.pump();

    expect(find.text('JARVIS'), findsOneWidget);
  });
}
