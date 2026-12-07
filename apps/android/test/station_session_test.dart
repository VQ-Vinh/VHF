import 'package:prana_mobile/domain/station/station.dart';
import 'dart:async';
import 'package:flutter_test/flutter_test.dart';
import 'package:prana_mobile/runtime/station/station_session.dart';
import 'package:prana_mobile/runtime/vhf/live_controller.dart';

void main() {
  test(
    'a remote control lease makes the session view-only until it lapses',
    () {
      final now = DateTime.utc(2026, 12, 7, 8);
      StationModel station(DateTime expires) => StationModel(
        id: 's',
        name: 's',
        platform: 'linux',
        active: true,
        captureState: 'listening',
        observedGeneration: 1,
        sessionId: '',
        sequence: 0,
        lastSeenAt: now,
        desired: const DesiredState(
          running: true,
          targetLanguage: 'vi',
          retryGeneration: 0,
          generation: 1,
        ),
        controlLease: ControlLease(
          holderUid: 'operator',
          holderKind: 'operator',
          expiresAt: expires,
        ),
      );
      final session = StationSession(
        uid: 'u',
        stationId: 's',
        rx: LiveUxController(
          stationId: 's',
          send: ({running, targetLanguage, retry = false}) async {},
        ),
      );
      addTearDown(session.dispose);

      session.synchronize(
        station(now.add(const Duration(minutes: 1))),
        now,
        true,
      );
      expect(session.state.viewOnly, isTrue);
      expect(session.state.online, isTrue);
      expect(session.state.apiOnline, isTrue);

      session.synchronize(station(now), now, true);
      expect(session.state.viewOnly, isFalse);
    },
  );

  test('RX command completion after session disposal is ignored', () async {
    final pending = Completer<void>();
    final rx = LiveUxController(
      stationId: 's',
      send: ({running, targetLanguage, retry = false}) => pending.future,
    );
    final station = StationModel(
      id: 's',
      name: 's',
      platform: 'linux',
      active: true,
      captureState: 'idle',
      observedGeneration: 0,
      sessionId: '',
      sequence: 0,
      lastSeenAt: null,
      desired: const DesiredState(
        running: false,
        targetLanguage: 'vi',
        retryGeneration: 0,
        generation: 0,
      ),
    );
    var notifications = 0;
    rx.addListener(() => notifications++);
    final request = rx.retry(station);
    rx.dispose();
    final before = notifications;
    pending.complete();
    await request;
    expect(notifications, before);
  });
}
