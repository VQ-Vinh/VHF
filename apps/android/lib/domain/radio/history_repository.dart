import 'results.dart';

abstract interface class HistoryRepository {
  Future<List<StationHistoryDay>> days(
    String stationId, {
    required int offset,
    String? timezone,
  });
  Future<List<TranslationResult>> rxResults(
    String stationId,
    String date, {
    required int offset,
    String? timezone,
  });
}
