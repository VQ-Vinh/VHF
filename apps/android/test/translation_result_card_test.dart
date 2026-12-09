import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prana_mobile/app/di/radio_providers.dart';
import 'package:prana_mobile/domain/radio/results.dart';
import 'package:prana_mobile/features/station/shared/widgets/translation_result_card.dart';
import 'package:prana_mobile/l10n/app_localizations.dart';

import 'translation_speech_test.dart'
    show FakeSourceAudioEngine, FakeSpeechEngine;

Future<void> pumpCard(WidgetTester tester, double confidence) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        speechEngineProvider.overrideWithValue(FakeSpeechEngine()),
        sourceAudioEngineProvider.overrideWithValue(FakeSourceAudioEngine()),
      ],
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(
          body: TranslationResultCard(
            showPlayback: false,
            result: TranslationResult(
              requestId: 'r',
              sessionId: 's',
              sequence: 1,
              transcript: 'Hello',
              translation: 'Xin chào',
              language: 'en',
              confidence: confidence,
              timestamp: DateTime.utc(2026, 12, 9, 10),
            ),
          ),
        ),
      ),
    ),
  );
}

void main() {
  testWidgets('a scored result shows its confidence', (tester) async {
    await pumpCard(tester, 0.87);
    expect(find.textContaining('87%'), findsOneWidget);
  });

  testWidgets('a result the model did not score shows no percentage', (
    tester,
  ) async {
    await pumpCard(tester, 0);
    expect(find.textContaining('EN'), findsOneWidget);
    expect(find.textContaining('%'), findsNothing);
  });
}
