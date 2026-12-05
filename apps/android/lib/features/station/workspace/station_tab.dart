/// Pages of a Station workspace. Live is the only primary page; History and
/// Settings are secondary pages reached from it.
enum StationPage {
  live,
  history,
  settings;

  /// Anything unknown lands on Live, including saved /control and /dashboard
  /// links from before the simulated Control tab was removed.
  static StationPage fromPath(String? value) =>
      values.firstWhere((page) => page.name == value, orElse: () => live);
}
