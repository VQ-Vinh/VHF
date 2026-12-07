import 'package:prana_mobile/domain/radio/history_repository.dart';
import 'package:prana_mobile/domain/radio/results.dart';

/// Loads RX history through a replaceable data boundary.
class HistoryController {
  HistoryController(this.repository);
  final HistoryRepository repository;
  Future<List<StationHistoryDay>> stationHistoryDays(
    String id, {
    required int timezoneOffsetMinutes,
    String? timezone,
  }) => repository.days(id, offset: timezoneOffsetMinutes, timezone: timezone);
  Future<List<TranslationResult>> stationHistoryDayResults(
    String id,
    String date, {
    required int timezoneOffsetMinutes,
    String? timezone,
  }) => repository.rxResults(
    id,
    date,
    offset: timezoneOffsetMinutes,
    timezone: timezone,
  );
}
