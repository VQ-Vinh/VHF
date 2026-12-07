import 'package:prana_mobile/core/service_messages.dart';
import 'package:prana_mobile/l10n/app_localizations.dart';
import 'package:prana_mobile/core/responsive.dart';
import 'package:prana_mobile/app/di/account_providers.dart';
import 'package:prana_mobile/app/di/radio_providers.dart';
import 'package:prana_mobile/app/di/station_providers.dart';
import 'package:prana_mobile/app/di/auth_providers.dart';
import 'package:prana_mobile/domain/radio/results.dart';
import 'package:prana_mobile/domain/radio/vhf_channel.dart';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:prana_mobile/core/languages.dart';
import 'package:prana_mobile/core/widgets.dart';
import 'package:prana_mobile/domain/station/station.dart';
import 'package:prana_mobile/data/network/prana_api.dart';
import 'package:prana_mobile/features/station/shared/widgets/translation_result_card.dart';
import 'package:prana_mobile/runtime/vhf/live_controller.dart';
import 'package:prana_mobile/features/station/radio/presentation/widgets/console_language_menu.dart';
import 'package:prana_mobile/features/station/radio/presentation/widgets/console_palette.dart';
import 'package:prana_mobile/features/station/radio/presentation/widgets/live_waveform.dart';

part 'widgets/live_feed.dart';
part 'widgets/language_strip.dart';
part 'widgets/live_header.dart';

class LiveScreen extends ConsumerStatefulWidget {
  const LiveScreen({
    super.key,
    required this.stationId,
    this.active = true,
    this.embedded = false,
    this.onHistory,
  });
  final bool active;
  final bool embedded;
  final VoidCallback? onHistory;
  final String stationId;

  @override
  ConsumerState<LiveScreen> createState() => _LiveScreenState();
}

bool canToggleLiveStation({
  required bool online,
  required bool running,
  required bool busy,
  required bool commandPending,
  bool commandFailed = false,
  bool viewOnly = false,
}) =>
    // A remote operator holds the control lease. Nothing this client sends
    // would be accepted, so the toggle must not look available.
    !viewOnly &&
    (online || running) &&
    !busy &&
    // An offline Station can never acknowledge the generation, so treating its
    // command as pending would lock the toggle until it comes back.
    (!commandPending || commandFailed || !online);

class _LiveScreenState extends ConsumerState<LiveScreen> {
  String? _dismissedProcessingError;

  void _showHistory() => widget.onHistory?.call();

  @override
  Widget build(BuildContext context) {
    ref.watch(stationSessionProvider(widget.stationId));
    final stationValue = ref.watch(stationProvider(widget.stationId));
    final now = ref.watch(stationClockProvider).value ?? DateTime.now();
    final apiOnline = ref.watch(apiHealthProvider).value ?? false;
    return stationValue.when(
      loading:
          () => const ResponsiveScaffold(
            body: Center(child: CircularProgressIndicator()),
          ),
      error:
          (error, _) => ResponsiveScaffold(
            appBar: ResponsiveHeader(),
            body: ErrorState(
              title: AppLocalizations.of(context).loadFailedTitle,
              message: localizedErrorMessage(context, error),
              retryLabel: AppLocalizations.of(context).retry,
              onRetry: () => ref.invalidate(stationProvider(widget.stationId)),
            ),
          ),
      data: (station) {
        if (station == null) {
          return ResponsiveScaffold(
            body: EmptyState(
              icon: Icons.radio,
              title: AppLocalizations.of(context).stationMissing,
            ),
          );
        }

        final online = station.isOnlineAt(now);
        // A remote operator console holds the control lease. The owner keeps
        // every read; only the controls go away until the lease lapses.
        final viewOnly = station.controlHeldByOther(now);
        final controller = ref.watch(
          liveUxControllerProvider(widget.stationId),
        );
        final ux = controller.state;
        final commandFailed =
            station.commandError != null &&
            station.commandFailedGeneration >= station.desired.generation;
        final resultsKey = (
          stationId: widget.stationId,
          localDate: localDateKey(now),
          timezoneOffsetMinutes: now.timeZoneOffset.inMinutes,
          timezone: ref.watch(userRegionProvider).timezoneName,
        );
        final results = ref.watch(liveResultsProvider(resultsKey));
        final items = results.value ?? const <TranslationResult>[];
        // Results arrive oldest first, so the newest one — the only one the
        // feed shows — is the last entry.
        final detectedLanguage =
            items.isEmpty || items.last.language.isEmpty
                ? null
                : items.last.language;
        final targetLanguage =
            ux.optimisticLanguage ?? station.desired.targetLanguage;
        final processingErrorKey =
            '${station.lastError ?? ''}|${station.sequence}';
        final showProcessingError =
            !station.retrying &&
            (station.lastError?.isNotEmpty ?? false) &&
            _dismissedProcessingError != processingErrorKey;
        void retryConnection() {
          ref.invalidate(apiHealthProvider);
          ref.invalidate(stationProvider(widget.stationId));
          ref.invalidate(liveResultsProvider(resultsKey));
        }

        // Only a reachable, running Station that is capturing is listening.
        final listening =
            online &&
            station.desired.running &&
            (station.captureState == 'recording' ||
                station.captureState == 'listening');
        final header = LiveHeader(
          embedded: widget.embedded,
          toolbarHeight: MediaQuery.textScalerOf(
            context,
          ).scale(44).clamp(64, 120),
          station: station,
          online: online,
          ux: ux,
          apiOnline: apiOnline,
          now: now,
          channel: ref.watch(vhfChannelProvider),
          onToggle:
              canToggleLiveStation(
                    online: online,
                    running: station.desired.running,
                    busy: ux.busy,
                    commandPending: station.commandPending,
                    commandFailed: commandFailed,
                    viewOnly: viewOnly,
                  )
                  ? () =>
                      controller.setRunning(station, !station.desired.running)
                  : null,
        );
        final palette = ConsolePalette.of(context);
        final body = ColoredBox(
          color: palette.background,
          // One scroll owner for the whole console, so a landscape phone
          // scrolls instead of overflowing.
          child: SingleChildScrollView(
            key: const PageStorageKey('live-scroll'),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              mainAxisSize: MainAxisSize.min,
              children: [
                // In the scroll, not the app bar slot. Inside the
                // workspace at 320dp and text scale 2.0 the tab has
                // about 300dp, and a pinned header that tall left
                // no room for anything, overflowing by 49dp.
                header,
                LanguageStrip(
                  detectedLanguage: detectedLanguage,
                  targetLanguage: targetLanguage,
                  enabled: online && !ux.busy && !viewOnly,
                  onChanged: (value) => controller.setLanguage(station, value),
                ),
                _QuotaBanner(account: ref.watch(accountProvider)),
                if (viewOnly)
                  _RemoteControlBanner(controller: station.controllerLabel),
                if (station.retrying)
                  _RetryingBanner(attempt: station.retryAttempt),
                if (ux.error != null)
                  _CommandErrorBanner(
                    error: localizedServiceMessage(context, ux.error!),
                    onDismiss: controller.dismissError,
                    showDismiss: !commandFailed,
                    actionLabel:
                        commandFailed
                            ? AppLocalizations.of(context).retry
                            : null,
                    onAction:
                        commandFailed && online && !controller.state.busy
                            ? () => controller.retry(station)
                            : null,
                    secondaryActionLabel:
                        commandFailed
                            ? AppLocalizations.of(context).stop
                            : null,
                    onSecondaryAction:
                        commandFailed && online && !controller.state.busy
                            ? () => controller.setRunning(station, false)
                            : null,
                  ),
                if (showProcessingError)
                  _CommandErrorBanner(
                    error: localizedServiceMessage(
                      context,
                      stationErrorKey(station.lastError!),
                    ),
                    onDismiss:
                        () => setState(
                          () => _dismissedProcessingError = processingErrorKey,
                        ),
                    actionLabel: AppLocalizations.of(context).retry,
                    onAction:
                        online && !ux.busy && !station.retrying
                            ? () => controller.retry(station)
                            : null,
                  ),
                LiveFeedHeader(onHistory: _showHistory),
                _TranslationFeed(
                  value: results,
                  onRetry: retryConnection,
                  listening: listening,
                ),
              ],
            ),
          ),
        );
        return ResponsiveScaffold(body: body);
      },
    );
  }
}
