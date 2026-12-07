import 'package:prana_mobile/l10n/app_localizations.dart';
import 'package:prana_mobile/features/station/history/history_screen.dart';
import 'dart:async';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:prana_mobile/app/di/auth_providers.dart';
import 'package:prana_mobile/app/di/account_providers.dart';
import 'package:prana_mobile/app/di/history_providers.dart';
import 'package:prana_mobile/app/di/radio_providers.dart';
import 'package:prana_mobile/app/di/station_providers.dart';
import 'package:prana_mobile/core/theme.dart';
import 'package:prana_mobile/domain/station/station.dart';
import 'package:prana_mobile/domain/radio/history_repository.dart';
import 'package:prana_mobile/domain/radio/results.dart';
import 'package:prana_mobile/domain/radio/speech_engine.dart';
import 'package:prana_mobile/domain/radio/source_audio_engine.dart';
import 'package:prana_mobile/features/station/workspace/station_workspace_screen.dart';
import 'package:prana_mobile/features/station/workspace/station_tab.dart';
import 'package:prana_mobile/runtime/station/station_runtime_host.dart';
import 'support/fake_station_repository.dart';

class _User extends Fake implements User {
  @override
  String get uid => identity;
  _User([this.identity = 'owner']);
  final String identity;
}

class _Speech implements SpeechEngine {
  final spoken = <String>[];
  @override
  Future<String?> resolveLocale(String locale) async => locale;
  @override
  Future<void> speak(String text, String locale) async {
    spoken.add(text);
  }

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

class _History implements HistoryRepository {
  @override
  Future<List<StationHistoryDay>> days(
    String stationId, {
    required int offset,
    String? timezone,
  }) async => [];
  @override
  Future<List<TranslationResult>> rxResults(
    String stationId,
    String date, {
    required int offset,
    String? timezone,
  }) async => [];
}

void main() {
  for (final (running, initialPage) in [
    (false, 'live'),
    (true, 'live'),
    // A saved link from before the Control tab was removed opens Live.
    (false, 'control'),
    (false, 'history'),
    (false, 'settings'),
  ]) {
    testWidgets(
      'workspace retains runtime across pages, running=$running initial=$initialPage',
      (tester) async {
        final previousErrorHandler = FlutterError.onError;
        FlutterError.onError = (details) {
          debugPrint(details.toString());
          previousErrorHandler?.call(details);
        };
        addTearDown(() => FlutterError.onError = previousErrorHandler);
        tester.view.physicalSize = const Size(1024, 768);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        tester.platformDispatcher.localesTestValue = const [Locale('en')];
        addTearDown(tester.platformDispatcher.clearLocalesTestValue);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        FlutterSecureStorage.setMockInitialValues({});
        final authChanges = StreamController<User?>.broadcast();
        final now = DateTime.now();
        final station = StationModel(
          id: 's',
          name: 'PRANA Station',
          platform: 'linux',
          active: true,
          captureState: running ? 'listening' : 'idle',
          desired: DesiredState(
            running: running,
            targetLanguage: 'vi',
            retryGeneration: 0,
            generation: 7,
          ),
          observedGeneration: 7,
          sessionId: 'existing-session',
          sequence: 4,
          lastSeenAt: now,
          capabilities: const StationCapabilities(
            capabilityHash: 'test',
            captureModes: ['device', 'loopback'],
            audioDevices: [],
            storagePath: '',
          ),
        );
        final projectionChanges = StreamController<StationModel?>.broadcast();
        final repository = FakeStationRepository(
          station,
          updates: projectionChanges.stream,
        );
        final speech = _Speech();
        final results = StreamController<List<TranslationResult>>.broadcast();
        final router = GoRouter(
          initialLocation: '/stations/s/$initialPage',
          routes: [
            GoRoute(
              path: '/stations',
              builder: (_, _) => const Scaffold(body: Text('Station list')),
            ),
            GoRoute(
              path: '/stations/:id/:tab',
              pageBuilder:
                  (_, state) => MaterialPage<void>(
                    key: const ValueKey('workspace-s'),
                    child: StationWorkspaceScreen(
                      stationId: state.pathParameters['id']!,
                      page: StationPage.fromPath(state.pathParameters['tab']),
                    ),
                  ),
            ),
          ],
        );
        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              authStateProvider.overrideWith((ref) async* {
                yield _User();
                yield* authChanges.stream;
              }),
              stationRepositoryProvider.overrideWithValue(repository),
              accountProvider.overrideWith((ref) async => <String, dynamic>{}),
              apiHealthProvider.overrideWith((ref) => Stream.value(true)),
              stationClockProvider.overrideWith((ref) => Stream.value(now)),
              liveResultsProvider.overrideWith((ref, key) => results.stream),
              speechEngineProvider.overrideWithValue(speech),
              sourceAudioEngineProvider.overrideWithValue(_Audio()),
              historyRepositoryProvider.overrideWithValue(_History()),
            ],
            child: MaterialApp.router(
              theme: PranaTheme.light(),

              supportedLocales: AppLocalizations.supportedLocales,
              localizationsDelegates: const [
                AppLocalizations.delegate,
                GlobalMaterialLocalizations.delegate,
                GlobalWidgetsLocalizations.delegate,
                GlobalCupertinoLocalizations.delegate,
              ],
              builder: (_, child) => StationRuntimeHost(child: child!),
              routerConfig: router,
            ),
          ),
        );
        for (var i = 0; i < 5; i++) {
          await tester.pump(const Duration(milliseconds: 100));
        }
        final container = ProviderScope.containerOf(
          tester.element(find.byType(StationWorkspaceScreen)),
        );
        final session = container.read(stationSessionProvider('s'));
        bool sessionDisposed() {
          try {
            return !ChangeNotifier.debugAssertNotDisposed(session);
          } on FlutterError {
            return true;
          }
        }

        Future<void> settlePage() async {
          for (var i = 0; i < 4; i++) {
            await tester.pump(const Duration(milliseconds: 100));
          }
        }

        Future<void> backPage() async {
          await tester.tap(find.byKey(const ValueKey('workspace-back')));
          await settlePage();
        }

        // Live is the only primary page; History and Settings open from it.
        final onLive = find.byKey(const ValueKey('live-history-button'));
        Future<void> openPage(String page) async {
          while (onLive.evaluate().isEmpty) {
            await backPage();
          }
          if (page == 'live') return;
          final finder = find.byKey(
            ValueKey(
              page == 'history'
                  ? 'live-history-button'
                  : 'station-settings-button',
            ),
          );
          await tester.ensureVisible(finder);
          await tester.tap(finder);
          await settlePage();
        }

        if (initialPage == 'history' || initialPage == 'settings') {
          expect(onLive, findsNothing);
          await backPage();
          expect(
            router.routeInformationProvider.value.uri.path,
            '/stations/s/live',
          );
        }
        await openPage('live');
        expect(onLive, findsOneWidget);
        // One primary page: no tab strip.
        expect(find.byKey(const ValueKey('station-tab-live')), findsNothing);
        expect(find.byIcon(Icons.settings_outlined), findsOneWidget);
        await openPage('settings');
        await backPage();
        expect(
          router.routeInformationProvider.value.uri.path,
          '/stations/s/live',
        );

        results.add([]);
        await tester.pump();
        await tester.pump();
        await tester.pump();
        results.add([
          TranslationResult(
            requestId: 'r',
            sessionId: 'existing-session',
            sequence: 5,
            transcript: 'Hello',
            translation: 'New RX result',
            language: 'en',
            targetLanguage: 'vi',
            confidence: 1,
            timestamp: now,
          ),
        ]);
        await tester.pump();
        await tester.pump();
        expect(speech.spoken, ['New RX result']);
        for (final tab in ['live', 'history', 'settings', 'live']) {
          await openPage(tab);
          for (var i = 0; i < 4; i++) {
            await tester.pump(const Duration(milliseconds: 100));
          }
          expect(
            identical(container.read(stationSessionProvider('s')), session),
            true,
          );
          expect(tester.takeException(), isNull);
        }
        await openPage('history');
        final historyState = tester.state<HistoryScreenState>(
          find.byType(HistoryScreen),
        );
        await openPage('settings');
        await backPage();
        expect(
          router.routeInformationProvider.value.uri.path,
          '/stations/s/live',
        );
        await openPage('history');
        expect(tester.state(find.byType(HistoryScreen)), same(historyState));
        await backPage();
        if (!running) {
          await openPage('settings');
          final mode = find.byType(SegmentedButton<String>);
          expect(
            tester.widget<SegmentedButton<String>>(mode).onSelectionChanged,
            isNotNull,
          );
          await tester.tap(find.text('LOOPBACK'));
          await settlePage();
          expect(tester.widget<SegmentedButton<String>>(mode).selected, {
            'loopback',
          });
          await backPage();
          await openPage('settings');
          expect(tester.widget<SegmentedButton<String>>(mode).selected, {
            'loopback',
          });
          await backPage();
        }
        if (!running && initialPage == 'live') {
          for (final size in [
            const Size(320, 800),
            const Size(375, 800),
            const Size(390, 800),
            const Size(400, 800),
            const Size(430, 800),
            const Size(768, 1024),
            const Size(768, 320),
            const Size(360, 800),
            const Size(800, 360),
            const Size(1024, 768),
            const Size(1280, 800),
            const Size(1440, 900),
            const Size(1920, 1080),
          ]) {
            for (final scale in [1.0, 1.5, 2.0]) {
              for (final locale in ['vi', 'en']) {
                tester.view.physicalSize = size;
                tester.platformDispatcher.textScaleFactorTestValue = scale;
                tester.platformDispatcher.localesTestValue = [Locale(locale)];
                await tester.pump();
                await tester.pump();
                expect(
                  tester.takeException(),
                  isNull,
                  reason: '$size / $scale / $locale',
                );
                for (final tab in ['live', 'history', 'settings']) {
                  await openPage(tab);
                  await tester.pump(const Duration(milliseconds: 200));
                  await tester.pump();
                  expect(
                    tester.takeException(),
                    isNull,
                    reason: '$tab / $size / $scale / $locale',
                  );
                }
              }
            }
          }
        }
        expect(repository.commands, isEmpty);
        expect(repository.watches, 1);
        expect(session.state.station?.sessionId, 'existing-session');
        expect(session.state.station?.desired.generation, 7);
        expect(sessionDisposed(), isFalse);
        expect(speech.spoken, ['New RX result']);
        tester.view.physicalSize = const Size(1024, 768);
        tester.platformDispatcher.textScaleFactorTestValue = 1;
        tester.platformDispatcher.localesTestValue = const [Locale('en')];
        await tester.pump();
        await openPage('live');
        await tester.tap(find.byKey(const ValueKey('workspace-back')));
        for (var i = 0; i < 5; i++) {
          await tester.pump(const Duration(milliseconds: 100));
        }
        expect(find.text('Station list'), findsOneWidget);
        expect(
          identical(container.read(stationSessionProvider('s')), session),
          true,
        );
        for (var i = 0; i < 10; i++) {
          await tester.pump(const Duration(milliseconds: 100));
        }
        expect(
          find.byType(StationWorkspaceScreen, skipOffstage: false),
          findsNothing,
        );
        expect(sessionDisposed(), isFalse);
        results.add([
          TranslationResult(
            requestId: 'after-back',
            sessionId: 'existing-session',
            sequence: 6,
            transcript: 'Hello again',
            translation: 'Audio after Back',
            language: 'en',
            targetLanguage: 'vi',
            confidence: 1,
            timestamp: now,
          ),
        ]);
        for (var i = 0; i < 4; i++) {
          await tester.pump();
        }
        expect(speech.spoken.last, 'Audio after Back');
        if (!running) {
          container.read(activeSpeechStationProvider.notifier).state =
              'second-station';
          for (var i = 0; i < 10; i++) {
            await tester.pump();
          }
          final second = container.read(
            stationSessionProvider('second-station'),
          );
          expect(second.stationId, 'second-station');
          expect(second.uid, 'owner');
          expect(identical(second, session), false);
          expect(sessionDisposed(), isTrue);
          projectionChanges.add(null);
          for (var i = 0; i < 10; i++) {
            await tester.pump();
          }
          expect(container.read(activeSpeechStationProvider), isNull);
        }
        authChanges.add(_User('other-user'));
        for (var i = 0; i < 5; i++) {
          await tester.pump();
        }
        expect(container.read(activeSpeechStationProvider), isNull);
        expect(sessionDisposed(), isTrue);
        authChanges.add(null);
        for (var i = 0; i < 5; i++) {
          await tester.pump();
        }
        expect(container.read(activeSpeechStationProvider), isNull);
        expect(repository.commands, isEmpty);
        await tester.pumpWidget(const SizedBox.shrink());
        router.dispose();
        await projectionChanges.close();
        await authChanges.close();
        await results.close();
      },
    );
  }
}
