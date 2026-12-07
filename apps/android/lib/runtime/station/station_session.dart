import 'package:flutter/foundation.dart';
import 'package:prana_mobile/domain/station/station.dart';
import 'package:prana_mobile/runtime/vhf/live_controller.dart';

/// Phone-side session only. Remote capture/VAD/processing remain on Station/Cloud.
class StationRuntimeState {
  const StationRuntimeState({
    this.station,
    this.online = false,
    this.apiOnline = false,
    this.viewOnly = false,
  });
  final StationModel? station;
  final bool online;
  final bool apiOnline;

  /// A remote operator holds the control lease. Everything stays readable;
  /// only the controls are withdrawn.
  final bool viewOnly;
}

class StationSession extends ChangeNotifier {
  StationSession({
    required this.uid,
    required this.stationId,
    required this.rx,
  }) {
    rx.addListener(_changed);
  }
  final String uid;
  final String stationId;
  final LiveUxController rx;
  StationRuntimeState state = const StationRuntimeState();
  bool _disposed = false;
  void _changed() {
    if (!_disposed) notifyListeners();
  }

  void synchronize(StationModel station, DateTime now, bool apiOnline) {
    if (_disposed) return;
    final online = station.isOnlineAt(now);
    // The 1 Hz clock that already drives this call is what expires the lease:
    // when it lapses, the next tick simply reports viewOnly false again.
    final viewOnly = station.controlHeldByOther(now);
    state = StationRuntimeState(
      station: station,
      online: online,
      apiOnline: apiOnline,
      viewOnly: viewOnly,
    );
    rx.synchronize(station, online: online, viewOnly: viewOnly);
    _changed();
  }

  @override
  void dispose() {
    _disposed = true;
    rx.removeListener(_changed);
    rx.dispose();
    super.dispose();
  }
}
