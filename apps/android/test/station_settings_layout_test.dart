import 'package:prana_mobile/l10n/app_localizations.dart';
import 'support/fake_station_repository.dart';
import 'package:prana_mobile/app/di/station_providers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prana_mobile/core/theme.dart';
import 'package:prana_mobile/features/station/settings/station_settings_screen.dart';
import 'package:prana_mobile/domain/station/station.dart';

void main() {
  final now = DateTime(2026, 7, 27, 12);

  StationModel station({
    String captureMode = 'device',
    String audioDeviceId = 'device-id',
    int observedGeneration = 1,
    int desiredGeneration = 1,
    String storageFolder = 'Station_station-',
    bool secondSoundCard = false,
  }) => StationModel(
    id: 'station-1',
    name: 'Station',
    storageFolder: storageFolder,
    platform: 'windows',
    active: true,
    captureState: 'idle',
    desired: DesiredState(
      running: false,
      targetLanguage: 'vi',
      retryGeneration: 0,
      captureMode: captureMode,
      audioDeviceId: audioDeviceId,
      generation: desiredGeneration,
    ),
    observedGeneration: observedGeneration,
    sessionId: '',
    sequence: 0,
    lastSeenAt: now,
    capabilities: StationCapabilities(
      capabilityHash: 'hash',
      captureModes: const ['device', 'loopback'],
      audioDevices: [
        const StationAudioDevice(
          id: 'loopback-id',
          name: 'Speaker (Realtek Audio) [Loopback]',
          mode: 'loopback',
          inputChannels: 2,
          outputChannels: 0,
          sampleRate: 48000,
          hostApi: 'Windows WASAPI',
        ),
        // The USB card the radio is wired to: half-duplex, in and out.
        const StationAudioDevice(
          id: 'device-id',
          name: 'USB Audio Device: - (hw:3,0)',
          mode: 'device',
          inputChannels: 1,
          outputChannels: 2,
          sampleRate: 44100,
          hostApi: 'ALSA',
        ),
        if (secondSoundCard)
          const StationAudioDevice(
            id: 'second-output-id',
            name: 'USB Audio Device: - (hw:4,0)',
            mode: 'device',
            inputChannels: 1,
            outputChannels: 2,
            sampleRate: 44100,
            hostApi: 'ALSA',
          ),
      ],
      storagePath:
          r'D:\A very long Station storage folder\with several nested folders',
      updatedAt: now,
    ),
    activeCaptureMode: captureMode,
    activeAudioDeviceId: audioDeviceId,
  );

  Widget harness(StationModel value, {double textScale = 1}) => ProviderScope(
    overrides: [
      stationRepositoryProvider.overrideWith(
        (ref) => FakeStationRepository(value),
      ),
      stationProvider.overrideWith((ref, stationId) => Stream.value(value)),
      stationClockProvider.overrideWith((ref) => Stream.value(now)),
    ],
    child: MaterialApp(
      theme: PranaTheme.light(),
      locale: const Locale('vi'),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder:
          (context, child) => MediaQuery(
            data: MediaQuery.of(
              context,
            ).copyWith(textScaler: TextScaler.linear(textScale)),
            child: child!,
          ),
      home: const StationSettingsScreen(stationId: 'station-1'),
    ),
  );

  FilledButton saveButton(WidgetTester tester) => tester.widget<FilledButton>(
    find.widgetWithText(FilledButton, 'Lưu thay đổi'),
  );

  testWidgets('the station code moved out to Account and plan', (tester) async {
    await tester.pumpWidget(harness(station(storageFolder: 'VINH_0f90cd8e')));
    await tester.pumpAndSettle();

    expect(find.text('Mã trạm'), findsNothing);
    expect(find.text('VINH_0f90cd8e'), findsNothing);
    expect(find.byIcon(Icons.copy_outlined), findsNothing);
  });

  testWidgets('save is enabled only while capture settings are dirty', (
    tester,
  ) async {
    await tester.pumpWidget(harness(station()));
    await tester.pumpAndSettle();

    expect(find.text('Tự bắt đầu thu'), findsNothing);
    expect(saveButton(tester).onPressed, isNull);

    await tester.tap(find.text('LOOPBACK'));
    await tester.pump();
    expect(saveButton(tester).onPressed, isNotNull);

    await tester.tap(find.text('DEVICE'));
    await tester.pump();
    expect(saveButton(tester).onPressed, isNull);
  });

  testWidgets('the device card asks only for the RX input', (tester) async {
    // Even with two output-capable cards there is nothing to transmit through.
    await tester.pumpWidget(harness(station(secondSoundCard: true)));
    await tester.pumpAndSettle();

    expect(find.byKey(const ValueKey('tx-output-device')), findsNothing);
    expect(find.byKey(const ValueKey('tx-output-route')), findsNothing);
    expect(find.textContaining('TX'), findsNothing);
    expect(find.byType(DropdownButtonFormField<String>), findsOneWidget);

    final audioCard = find.ancestor(
      of: find.text('VHF Device'),
      matching: find.byType(Card),
    );
    final rescan = find.widgetWithText(OutlinedButton, 'Quét lại thiết bị');
    expect(find.descendant(of: audioCard, matching: rescan), findsOneWidget);
    final rxTop = tester.getTopLeft(find.text('Thiết bị âm thanh')).dy;
    expect(tester.getTopLeft(rescan).dy, greaterThan(rxTop));
    expect(saveButton(tester).onPressed, isNull);
    // The Laptop-only wording is gone; a Station can be a Pi.
    expect(find.textContaining('Laptop'), findsNothing);
  });

  testWidgets('settings layout fits a narrow screen with scaled text', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 720);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(harness(station(), textScale: 1.3));
    await tester.pumpAndSettle();

    expect(find.text('VHF Device'), findsOneWidget);
    // Settings carry the VHF device only; the old placeholder modules are gone.
    for (final name in ['Speed Device', 'Device 3', 'Device 4']) {
      expect(find.text(name, skipOffstage: false), findsNothing);
    }
    await tester.scrollUntilVisible(find.text('Thông tin Station'), 250);
    expect(find.text('Thông tin Station'), findsOneWidget);
    expect(find.text('Lưu thay đổi'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('pending Station command disables the save action', (
    tester,
  ) async {
    await tester.pumpWidget(
      harness(station(observedGeneration: 1, desiredGeneration: 2)),
    );
    await tester.pump();

    expect(find.text('Đang áp dụng…'), findsOneWidget);
    expect(
      tester
          .widget<FilledButton>(
            find.widgetWithText(FilledButton, 'Đang áp dụng…'),
          )
          .onPressed,
      isNull,
    );
  });
}
