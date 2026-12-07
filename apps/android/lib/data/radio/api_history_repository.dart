import 'package:prana_mobile/domain/radio/history_repository.dart';
import 'package:prana_mobile/domain/radio/results.dart';
import 'package:prana_mobile/data/network/prana_api.dart';

class ApiHistoryRepository implements HistoryRepository {
  ApiHistoryRepository(this.api);
  final PranaApi api;
  @override
  Future<List<StationHistoryDay>> days(
    String stationId, {
    required int offset,
    String? timezone,
  }) => api.stationHistoryDays(
    stationId,
    timezoneOffsetMinutes: offset,
    timezone: timezone,
  );
  @override
  Future<List<TranslationResult>> rxResults(
    String stationId,
    String date, {
    required int offset,
    String? timezone,
  }) => api.stationHistoryDayResults(
    stationId,
    date,
    timezoneOffsetMinutes: offset,
    timezone: timezone,
  );
}
