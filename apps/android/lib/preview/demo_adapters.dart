import 'dart:async';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:prana_mobile/data/auth/authentication_service.dart';
import 'package:prana_mobile/domain/station/station.dart';
import 'package:prana_mobile/domain/station/station_repository.dart';
import 'package:prana_mobile/domain/radio/source_audio_engine.dart';
import 'package:prana_mobile/domain/radio/speech_engine.dart';
import 'demo_store.dart';

class DemoUser implements User {
  @override
  String get uid => 'ui-preview-user';
  @override
  String get email => 'captain@example.invalid';
  @override
  String get displayName => 'Demo Captain';
  @override
  bool get emailVerified => true;
  @override
  bool get isAnonymous => false;
  @override
  String? get photoURL => null;
  @override
  List<UserInfo> get providerData => [];
  @override
  dynamic noSuchMethod(Invocation invocation) =>
      throw UnsupportedError('No Firebase in UI Preview');
}

class DemoAuthentication implements AuthenticationService {
  DemoAuthentication({this.onSignOut});
  final void Function()? onSignOut;
  User? user = DemoUser();
  final _changes = StreamController<User?>.broadcast(sync: true);
  Stream<User?> watch() => Stream<User?>.multi((controller) {
    final sub = _changes.stream.listen(controller.addSync);
    controller.addSync(user);
    controller.onCancel = sub.cancel;
  });
  void enter() {
    user = DemoUser();
    _changes.add(user);
  }

  @override
  Future<void> signOut() async {
    user = null;
    _changes.add(null);
    onSignOut?.call();
  }

  @override
  Future<void> signIn({
    required String email,
    required String password,
  }) async => enter();
  @override
  Future<void> signUp({
    required String email,
    required String password,
  }) async => enter();
  @override
  Future<bool> signInWithGoogle() async =>
      throw UnsupportedError(
        'UI Preview — Google sign-in chưa hỗ trợ / unavailable',
      );
  @override
  Future<void> linkGoogle() async =>
      throw UnsupportedError(
        'UI Preview — Liên kết tài khoản chưa hỗ trợ / Account linking unavailable',
      );
  @override
  Future<void> sendPasswordReset(String email) async =>
      throw UnsupportedError('UI Preview — Không gửi email / No email is sent');
  @override
  Future<void> resendEmailVerification() async {}
  @override
  Future<bool> refreshEmailVerification() async => true;
  void dispose() => _changes.close();
}

class DemoStationRepository implements StationRepository {
  DemoStationRepository(this.store);
  final DemoStore store;
  Stream<T> _watch<T>(T Function() value) => Stream<T>.multi((controller) {
    store.projectionSubscriptions++;
    final sub = store.changes.stream.listen((_) => controller.addSync(value()));
    controller.addSync(value());
    controller.onCancel = () {
      store.projectionSubscriptions--;
      return sub.cancel();
    };
  });
  @override
  Stream<List<StationModel>> watchStations(String uid) =>
      _watch(() => store.stationModels);
  @override
  Stream<StationModel?> watchStation(String uid, String stationId) => _watch(
    () => store.stationModels.where((s) => s.id == stationId).firstOrNull,
  );
  @override
  Future<void> setDesiredState(
    String stationId, {
    bool? running,
    String? targetLanguage,
    String? captureMode,
    String? audioDeviceId,
    bool refreshCapabilities = false,
    bool retry = false,
  }) async => store.setDesired(
    stationId,
    running: running,
    targetLanguage: targetLanguage,
    captureMode: captureMode,
    audioDeviceId: audioDeviceId,
    refreshCapabilities: refreshCapabilities,
    retry: retry,
  );
}

/// Completes simulated playback on stop too; never accesses audio devices.
class DemoPlayback implements SourceAudioEngine, SpeechEngine {
  Timer? _timer;
  Completer<void>? _completion;
  bool get playing => _completion != null;
  Future<void> _simulate() {
    stop();
    final completion = _completion = Completer<void>();
    _timer = Timer(const Duration(seconds: 2), () => stop());
    return completion.future;
  }

  @override
  Future<void> play(String stationId, String sessionId, String requestId) =>
      _simulate();
  @override
  Future<String?> resolveLocale(String preferred) async => preferred;
  @override
  Future<void> speak(String text, String locale) => _simulate();
  @override
  Future<void> stop() async {
    _timer?.cancel();
    _completion?.complete();
    _completion = null;
  }

  @override
  Future<void> clearCache() => stop();
  Future<void> dispose() => stop();
}
