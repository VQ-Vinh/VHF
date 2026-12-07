import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prana_mobile/app/di/radio_providers.dart';
import 'package:prana_mobile/core/theme.dart';
import 'package:prana_mobile/domain/radio/source_audio_engine.dart';
import 'package:prana_mobile/domain/radio/speech_engine.dart';
import 'package:prana_mobile/domain/radio/vhf_channel.dart';
import 'package:prana_mobile/domain/station/station.dart';
import 'package:prana_mobile/features/station/radio/presentation/live_screen.dart';
import 'package:prana_mobile/l10n/app_localizations.dart';
import 'package:prana_mobile/runtime/vhf/live_controller.dart';
import 'package:prana_mobile/runtime/vhf/translation_speech.dart';

class _Speech implements SpeechEngine {
  @override
  Future<String?> resolveLocale(String locale) async => locale;
  @override
  Future<void> speak(String text, String locale) async {}
  @override
  Future<void> stop() async {}
}

class _Audio implements SourceAudioEngine {
  @override
  Future<void> play(String station, String session, String request) async {}
  @override
  Future<void> stop() async {}
  @override
  Future<void> clearCache() async {}
}

void main() {
  // Built once. A fresh ThemeData on every pump makes MaterialApp's
  // AnimatedTheme lerp for 200ms, which is the harness moving, not the console.
  final lightTheme = PranaTheme.light();
  final darkTheme = PranaTheme.dark();

  StationModel station({String capture = 'listening', bool running = true}) =>
      StationModel(
        id: 'station-1',
        name: 'VINH',
        platform: 'linux',
        active: true,
        captureState: capture,
        desired: DesiredState(
          running: running,
          targetLanguage: 'en',
          retryGeneration: 0,
          generation: 1,
        ),
        observedGeneration: 1,
        sessionId: 'session-1',
        sequence: 0,
        lastSeenAt: DateTime.now(),
      );

  /// The console as LiveScreen stacks it, without the Station providers.
  Widget console({
    StationModel? model,
    VhfChannel channel = const VhfChannel(16, simulated: true),
    bool apiOnline = true,
    bool dark = false,
    Locale locale = const Locale('en'),
    double scale = 1,
    bool reduceMotion = false,
  }) => ProviderScope(
    overrides: [
      translationSpeechProvider.overrideWith(
        (ref) => TranslationSpeechController(_Speech(), _Audio()),
      ),
    ],
    child: MaterialApp(
      theme: dark ? darkTheme : lightTheme,
      locale: locale,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder:
          (context, child) => MediaQuery(
            data: MediaQuery.of(context).copyWith(
              textScaler: TextScaler.linear(scale),
              disableAnimations: reduceMotion,
            ),
            child: child!,
          ),
      home: Scaffold(
        body: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              LiveHeader(
                station: model ?? station(),
                online: true,
                ux: const LiveUxState(),
                onToggle: () {},
                channel: channel,
                apiOnline: apiOnline,
                now: DateTime.utc(2026, 9, 11, 4, 48),
                embedded: true,
              ),
              LanguageStrip(
                detectedLanguage: 'vi',
                targetLanguage: 'en',
                enabled: true,
                onChanged: (_) {},
              ),
              LiveFeedHeader(onHistory: () {}),
            ],
          ),
        ),
      ),
    ),
  );

  testWidgets('the console fits every width, locale, text scale and theme', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    for (final size in const [
      Size(320, 800),
      Size(375, 812),
      Size(390, 844),
      Size(400, 800),
      Size(430, 932),
      Size(768, 1024),
      Size(1024, 768),
      Size(800, 320),
    ]) {
      for (final locale in const [Locale('vi'), Locale('en')]) {
        for (final scale in const [1.0, 1.5, 2.0]) {
          for (final dark in const [false, true]) {
            final reason = '$size/${locale.languageCode}/$scale/dark=$dark';
            tester.view.physicalSize = size;
            await tester.pumpWidget(
              console(dark: dark, locale: locale, scale: scale),
            );
            await tester.pump();
            expect(tester.takeException(), isNull, reason: reason);
            for (final key in const [
              'live-toggle-button',
              'live-channel',
              'input-language-field',
              'output-language-field',
              'live-api-status',
              'live-utc-clock',
            ]) {
              final rect = tester.getRect(find.byKey(ValueKey(key)));
              expect(
                rect.left,
                greaterThanOrEqualTo(0),
                reason: '$reason $key',
              );
              expect(
                rect.right,
                lessThanOrEqualTo(size.width),
                reason: '$reason $key',
              );
            }
            await tester.pumpWidget(const SizedBox.shrink());
          }
        }
      }
    }
  });

  testWidgets('the capture key breaks between words, never inside one', (
    tester,
  ) async {
    // Wide enough that the capture cell stays a key at every scale, which is
    // the narrow, two-line layout this is about.
    tester.view.physicalSize = const Size(1024, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    for (final locale in const [Locale('en'), Locale('vi')]) {
      for (final scale in const [1.0, 1.5, 2.0]) {
        for (final running in const [false, true]) {
          await tester.pumpWidget(
            console(
              model: station(
                capture: running ? 'listening' : 'idle',
                running: running,
              ),
              locale: locale,
              scale: scale,
              reduceMotion: true,
            ),
          );
          final finder = find.byKey(const ValueKey('live-toggle-label'));
          final words = tester.widget<Text>(finder).data!.split(' ').length;
          final lineHeight = 11 * 1.25 * scale;
          final lines = (tester.getSize(finder).height / lineHeight).round();
          expect(
            lines,
            lessThanOrEqualTo(words),
            reason: '${locale.languageCode}/$scale/running=$running',
          );
          await tester.pumpWidget(const SizedBox.shrink());
        }
      }
    }
  });

  testWidgets('the channel shows the number, and discloses the simulation', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();

    await tester.pumpWidget(console());
    expect(find.text('16'), findsOneWidget);
    // The cell carries the number alone; the disclosure rides the semantics
    // label, where it costs no space on a crowded hero row.
    expect(find.text('SIM'), findsNothing);
    expect(
      tester.getSemantics(find.byKey(const ValueKey('live-channel'))).label,
      contains('SIM'),
    );

    await tester.pumpWidget(console(locale: const Locale('vi')));
    expect(
      tester.getSemantics(find.byKey(const ValueKey('live-channel'))).label,
      contains('MÔ PHỎNG'),
    );

    // A channel a real source reports says nothing about simulation.
    await tester.pumpWidget(
      console(channel: const VhfChannel(72, simulated: false)),
    );
    expect(find.text('72'), findsOneWidget);
    expect(
      tester.getSemantics(find.byKey(const ValueKey('live-channel'))).label,
      isNot(contains('SIM')),
    );
    semantics.dispose();
  });

  testWidgets('the heard language reads as a name, between two rules', (
    tester,
  ) async {
    await tester.pumpWidget(console());

    // The name only: the two-letter code said the same thing twice. Scoped to
    // the field, because the feed may name a language of its own.
    expect(
      find.descendant(
        of: find.byKey(const ValueKey('input-language-field')),
        matching: find.text('Tiếng Việt'),
      ),
      findsOneWidget,
    );
    expect(find.text('VI'), findsNothing);

    // The arrow sits in its own bay between the two fields: rule, arrow, rule.
    final heard = tester.getRect(
      find.byKey(const ValueKey('input-language-field')),
    );
    final target = tester.getRect(
      find.byKey(const ValueKey('output-language-field')),
    );
    final arrow = tester.getRect(find.byIcon(Icons.arrow_forward));
    final rules =
        tester.widgetList<VerticalDivider>(find.byType(VerticalDivider)).length;
    expect(rules, greaterThanOrEqualTo(2));
    expect(arrow.left, greaterThan(heard.right));
    expect(arrow.right, lessThan(target.left));
    expect(
      arrow.center.dx - heard.right,
      closeTo(target.left - arrow.center.dx, 1),
      reason: 'centred between the fields',
    );
  });

  testWidgets('speech on the channel reads as RX RECEIVING', (tester) async {
    await tester.pumpWidget(console(model: station(capture: 'recording')));
    expect(find.text('RX RECEIVING'), findsOneWidget);
    expect(find.text('RX RECORDING'), findsNothing);
  });

  testWidgets('the header shows the API link and the UTC clock', (
    tester,
  ) async {
    await tester.pumpWidget(console(reduceMotion: true));
    expect(find.text('API READY'), findsOneWidget);
    expect(find.text('04:48 UTC'), findsOneWidget);
    expect(find.textContaining('TX'), findsNothing);

    await tester.pumpWidget(console(apiOnline: false, reduceMotion: true));
    expect(find.text('API OFFLINE'), findsOneWidget);
  });

  testWidgets('nothing loops unless something is happening', (tester) async {
    // Capture stopped: no blinking dot, no sweep, a flat waveform.
    await tester.pumpWidget(
      console(model: station(capture: 'idle', running: false)),
    );
    await tester.pump();
    expect(tester.binding.transientCallbackCount, 0, reason: 'idle');
    expect(tester.binding.hasScheduledFrame, isFalse, reason: 'idle');

    // Listening: the RX dot blinks.
    await tester.pumpWidget(console());
    await tester.pump();
    expect(tester.binding.hasScheduledFrame, isTrue, reason: 'listening');
    // Let finite transitions finish before measuring: going from stopped to
    // running recolours the capture key, and Material crossfades that over
    // 200ms. That is a transition that ends, not a loop.
    await tester.pump(const Duration(milliseconds: 300));

    // Same state under reduced motion: still, and still readable.
    // One more frame than idle: stopping a running loop resets it to rest,
    // and drawing that rest is the last frame it asks for.
    await tester.pumpWidget(console(reduceMotion: true));
    await tester.pump();
    await tester.pump();
    expect(tester.binding.transientCallbackCount, 0, reason: 'reduced');
    expect(tester.binding.hasScheduledFrame, isFalse, reason: 'reduced');
    expect(find.text('RX LISTENING'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
