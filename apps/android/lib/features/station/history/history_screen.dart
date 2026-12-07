import 'package:prana_mobile/core/service_messages.dart';
import 'package:prana_mobile/l10n/app_localizations.dart';
import 'package:prana_mobile/core/responsive.dart';
import 'package:prana_mobile/app/di/history_providers.dart';
import 'package:prana_mobile/app/di/auth_providers.dart';
import 'package:prana_mobile/domain/radio/results.dart';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import 'package:prana_mobile/core/widgets.dart';
import 'package:prana_mobile/features/station/shared/widgets/translation_result_card.dart';

class HistoryScreen extends ConsumerStatefulWidget {
  const HistoryScreen({
    super.key,
    required this.stationId,
    this.embedded = false,
    this.active = true,
  });

  final String stationId;
  final bool embedded;
  final bool active;

  @override
  ConsumerState<HistoryScreen> createState() => HistoryScreenState();
}

class HistoryScreenState extends ConsumerState<HistoryScreen> {
  bool backToDays() {
    if (selectedDay == null) return false;
    setState(() => selectedDay = null);
    return true;
  }

  StationHistoryDay? selectedDay;
  late Future<List<StationHistoryDay>> days;

  int get timezoneOffsetMinutes => DateTime.now().timeZoneOffset.inMinutes;

  // The chosen country's zone, so days group the same way they are stored.
  String? get timezoneName => ref.read(userRegionProvider).timezoneName;

  @override
  void initState() {
    super.initState();
    days = _loadDays();
  }

  Future<List<StationHistoryDay>> _loadDays() => ref
      .read(historyControllerProvider)
      .stationHistoryDays(
        widget.stationId,
        timezoneOffsetMinutes: timezoneOffsetMinutes,
        timezone: timezoneName,
      );

  Future<void> _refresh() async {
    final refreshed = _loadDays();
    setState(() => days = refreshed);
    await refreshed;
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authStateProvider).value;
    if (user == null) return const SizedBox.shrink();
    if (selectedDay != null) {
      return _DayHistory(
        active: widget.active,
        stationId: widget.stationId,
        day: selectedDay!,
        timezoneOffsetMinutes: timezoneOffsetMinutes,
        timezoneName: timezoneName,
        onBack: () => setState(() => selectedDay = null),
      );
    }
    return ResponsiveScaffold(
      appBar:
          widget.embedded
              ? null
              : ResponsiveHeader(
                automaticallyImplyLeading: !widget.embedded,
                title: Text(AppLocalizations.of(context).history),
                actions: [
                  if (widget.embedded)
                    IconButton(
                      onPressed: () => Navigator.of(context).pop(),
                      icon: const Icon(Icons.close),
                    ),
                ],
              ),
      body: Column(
        children: [
          Expanded(
            child: FutureBuilder<List<StationHistoryDay>>(
              future: days,
              builder: (context, snapshot) {
                if (snapshot.hasError) {
                  return ErrorState(
                    title: AppLocalizations.of(context).loadFailedTitle,
                    message: localizedErrorMessage(context, snapshot.error),
                    retryLabel: AppLocalizations.of(context).retry,
                    onRetry: _refresh,
                  );
                }
                if (!snapshot.hasData) {
                  return const Center(child: CircularProgressIndicator());
                }
                if (snapshot.data!.isEmpty) {
                  return EmptyState(
                    icon: Icons.history,
                    title: AppLocalizations.of(context).noHistoryDays,
                    subtitle: AppLocalizations.of(context).noHistoryDaysBody,
                  );
                }
                return RefreshIndicator(
                  onRefresh: _refresh,
                  child: ListView.separated(
                    physics: const AlwaysScrollableScrollPhysics(),
                    padding: const EdgeInsets.all(16),
                    itemCount: snapshot.data!.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (_, index) {
                      final day = snapshot.data![index];
                      final date = DateFormat('dd/MM/yyyy').format(day.date);
                      final timeRange =
                          '${DateFormat.Hm().format(day.firstResultAt.toLocal())}'
                          '–${DateFormat.Hm().format(day.lastResultAt.toLocal())}';
                      return Card(
                        child: ListTile(
                          leading: const Icon(Icons.calendar_today_outlined),
                          title: Text(
                            AppLocalizations.of(context).historyDayTitle(date),
                          ),
                          subtitle: Text(
                            AppLocalizations.of(
                              context,
                            ).historyDaySummary(day.resultCount, timeRange),
                          ),
                          trailing: Icon(
                            // A locked day is past the plan window, so it will
                            // never unlock on its own.
                            day.locked
                                ? Icons.lock_outline
                                : Icons.chevron_right,
                          ),
                          onTap:
                              day.locked
                                  ? null
                                  : () => setState(() => selectedDay = day),
                        ),
                      );
                    },
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _DayHistory extends ConsumerStatefulWidget {
  const _DayHistory({
    required this.stationId,
    required this.day,
    required this.timezoneOffsetMinutes,
    required this.timezoneName,
    required this.onBack,
    this.active = true,
  });

  final String stationId;
  final StationHistoryDay day;
  final int timezoneOffsetMinutes;
  final String? timezoneName;
  final VoidCallback onBack;
  final bool active;

  @override
  ConsumerState<_DayHistory> createState() => _DayHistoryState();
}

class _DayHistoryState extends ConsumerState<_DayHistory> {
  final search = TextEditingController();
  late Future<List<TranslationResult>> results;
  String query = '';

  @override
  void initState() {
    super.initState();
    results = _loadResults();
  }

  Future<List<TranslationResult>> _loadResults() => ref
      .read(historyControllerProvider)
      .stationHistoryDayResults(
        widget.stationId,
        widget.day.apiDate,
        timezoneOffsetMinutes: widget.timezoneOffsetMinutes,
        timezone: widget.timezoneName,
      );

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  String _title(BuildContext context) => AppLocalizations.of(
    context,
  ).historyDayTitle(DateFormat('dd/MM/yyyy').format(widget.day.date));

  @override
  Widget build(BuildContext context) {
    return ResponsiveScaffold(
      appBar: ResponsiveHeader(
        leading: IconButton(
          onPressed: widget.onBack,
          icon: const Icon(Icons.arrow_back),
        ),
        title: Text(_title(context)),
      ),
      body: FutureBuilder<List<TranslationResult>>(
        future: results,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return ErrorState(
              title: AppLocalizations.of(context).loadFailedTitle,
              message: localizedErrorMessage(context, snapshot.error),
              retryLabel: AppLocalizations.of(context).retry,
              onRetry: () => setState(() => results = _loadResults()),
            );
          }
          if (!snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          final filtered =
              snapshot.data!.where((item) {
                final text =
                    '${item.transcript} ${item.translation}'.toLowerCase();
                return text.contains(query.toLowerCase());
              }).toList();
          return Column(
            children: [
              Padding(
                padding: const EdgeInsets.all(12),
                child: TextField(
                  controller: search,
                  onChanged: (value) => setState(() => query = value),
                  decoration: InputDecoration(
                    hintText: AppLocalizations.of(context).historySearch,
                    prefixIcon: const Icon(Icons.search),
                  ),
                ),
              ),
              Expanded(
                child: ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 6, 16, 18),
                  itemCount: filtered.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 10),
                  itemBuilder: (_, index) {
                    final item = filtered[index];
                    return TranslationResultCard(
                      key: ValueKey(item.requestId),
                      result: item,
                      showPlayback: false,
                    );
                  },
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
