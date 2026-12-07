// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get moduleDevices => 'Devices';

  @override
  String get stationUnavailable => 'Station unavailable';

  @override
  String get position => 'Position';

  @override
  String get stationOnline => 'Station Online';

  @override
  String get stationOffline => 'Station Offline';

  @override
  String get start => 'Start';

  @override
  String get stop => 'Stop';

  @override
  String get starting => 'Starting…';

  @override
  String get stopping => 'Stopping…';

  @override
  String get waiting => 'Waiting for station';

  @override
  String get history => 'History';

  @override
  String get enableLiveAudio => 'Enable automatic audio playback';

  @override
  String get disableLiveAudio => 'Disable automatic audio playback';

  @override
  String get rxHeard => 'Heard';

  @override
  String get rxTranslateTo => 'Translate to';

  @override
  String get detecting => 'Detecting';

  @override
  String get translations => 'Live translations';

  @override
  String get emptyTitle => 'Waiting for speech';

  @override
  String get emptyBody =>
      'Start capture to receive transcript and translation.';

  @override
  String get retry => 'Retry';

  @override
  String get rxAudioInputNotFound =>
      'No USB SoundCard input was found. Connect the device and try again.';

  @override
  String get rxStartFailed => 'The Station could not start RX.';

  @override
  String get rxControlTaken =>
      'A remote operator has taken control of this Station.';

  @override
  String stationRemotelyControlled(Object controller) {
    return '$controller is controlling this Station. Controls are locked until they release it.';
  }

  @override
  String get offline => 'Offline for more than 15 seconds';

  @override
  String get apiReady => 'API READY';

  @override
  String get apiError => 'API ERROR';

  @override
  String get quotaNear => 'You are nearing your plan usage limit.';

  @override
  String get quotaExhausted => 'Your plan usage limit has been reached.';

  @override
  String get settings => 'Settings';

  @override
  String get uiLanguage => 'Interface language';

  @override
  String get country => 'Country';

  @override
  String get countryNotSet => 'Not set';

  @override
  String get countrySearchHint => 'Search countries';

  @override
  String get selectCountry => 'Select country';

  @override
  String get selectTimezone => 'Select timezone';

  @override
  String get countryChangeNotice =>
      'New recordings are stored under this timezone\'s date.';

  @override
  String get stations => 'My stations';

  @override
  String get account => 'Account';

  @override
  String get pairStation => 'Pair station';

  @override
  String get noStation => 'No stations yet';

  @override
  String get noStationBody =>
      'Scan the device QR label or use a temporary pairing code.';

  @override
  String get signIn => 'Sign in';

  @override
  String get signUp => 'Sign up';

  @override
  String get signingIn => 'Working...';

  @override
  String get password => 'Password';

  @override
  String get confirmPassword => 'Confirm password';

  @override
  String get showPassword => 'Show password';

  @override
  String get hidePassword => 'Hide password';

  @override
  String get google => 'Continue with Google';

  @override
  String get googleSignUp => 'Sign up with Google';

  @override
  String get createAccount => 'Create account';

  @override
  String get authEmailRequired => 'Enter your email.';

  @override
  String get authInvalidEmail => 'Enter a valid email address.';

  @override
  String get authPasswordRequired => 'Enter your password.';

  @override
  String get authPasswordRequirements =>
      'Use at least 6 characters with an uppercase letter, a letter, and a number.';

  @override
  String get authConfirmRequired => 'Confirm your password.';

  @override
  String get authPasswordMismatch => 'The passwords do not match.';

  @override
  String get authInvalidCredentials => 'The email or password is incorrect.';

  @override
  String get authEmailInUse => 'This email is already in use.';

  @override
  String get authWeakPassword => 'The password is too weak.';

  @override
  String get authUserDisabled => 'This account has been disabled.';

  @override
  String get authTooManyRequests => 'Too many attempts. Try again later.';

  @override
  String get authNetworkError => 'Unable to connect. Check your network.';

  @override
  String get authGoogleError => 'Unable to sign in with Google.';

  @override
  String get authUnknownError => 'Authentication failed. Please try again.';

  @override
  String get verifyEmailTitle => 'Verify your email';

  @override
  String verifyEmailBody(Object email) {
    return 'We sent a verification link to $email. Open it before continuing.';
  }

  @override
  String get verificationCheck => 'I have verified';

  @override
  String get verificationStillPending => 'Your email is not verified yet.';

  @override
  String get verificationResent => 'A new verification email was sent.';

  @override
  String verificationResendWait(Object seconds) {
    return 'Resend in $seconds seconds';
  }

  @override
  String get confirmSignOut => 'Sign out?';

  @override
  String get confirmSignOutBody =>
      'Are you sure you want to sign out of PRANA ELEX?';

  @override
  String get tagline => 'Monitor and control your VHF stations.';

  @override
  String get accountPlan => 'Account and plan';

  @override
  String get signOut => 'Sign out';

  @override
  String get emailVerified => 'Email verified';

  @override
  String get emailUnverified => 'Email not verified';

  @override
  String get resendVerification => 'Resend verification email';

  @override
  String get deviceLabel => 'Device label';

  @override
  String get temporaryCode => 'Temporary code';

  @override
  String get scanQr => 'Open QR scanner';

  @override
  String get close => 'Close';

  @override
  String get loadStationError => 'Unable to load stations';

  @override
  String get noHistoryDays => 'No translation history yet';

  @override
  String get noHistoryDaysBody =>
      'Days containing translations will appear here.';

  @override
  String historyDayTitle(Object date) {
    return 'Date $date';
  }

  @override
  String historyDaySummary(Object count, Object range) {
    return '$count logs • $range';
  }

  @override
  String get syncing => 'Synchronizing';

  @override
  String get connectStation => 'Connect PRANA Station';

  @override
  String get labelHelp =>
      'Scan the fixed QR label attached to the Raspberry Pi or Laptop.';

  @override
  String get temporaryHelp =>
      'Use a temporary code created by a Laptop or legacy station.';

  @override
  String get activationHelp =>
      '16 characters, grouped automatically in blocks of four';

  @override
  String get stationMissing => 'Station no longer exists';

  @override
  String get realtimeError => 'Realtime connection lost';

  @override
  String get invalidPairingQr => 'This is not a PRANA ELEX pairing QR code.';

  @override
  String get invalidActivation =>
      'Enter a 10-character Setup ID and 16-character Activation Code.';

  @override
  String get invalidTemporaryPairing =>
      'Enter a Pairing ID and an 8-character temporary code.';

  @override
  String get stationSettings => 'Station settings';

  @override
  String get captureMode => 'Capture mode';

  @override
  String get audioDevice => 'Audio device';

  @override
  String get refreshDevices => 'Refresh devices';

  @override
  String get deviceScanChanged => 'The device list has been updated.';

  @override
  String get deviceScanUnchanged => 'Scan complete. No device changes found.';

  @override
  String get deviceScanTimeout =>
      'The Station did not return scan results. Check its connection.';

  @override
  String get audioSource => 'Audio source';

  @override
  String get stationInformation => 'Station information';

  @override
  String get stationCode => 'Station code';

  @override
  String get stationCodeHint =>
      'Send this code to the manufacturer when you need recordings extracted.';

  @override
  String get stationCodeCopied => 'Station code copied';

  @override
  String get copy => 'Copy';

  @override
  String get storagePath => 'Station storage path';

  @override
  String get activeCapture => 'Active capture configuration';

  @override
  String get lastDeviceScan => 'Last device scan';

  @override
  String get capabilitiesUnavailable =>
      'The Station has not reported audio capabilities.';

  @override
  String get save => 'Save changes';

  @override
  String get savingChanges => 'Saving…';

  @override
  String get applyingChanges => 'Applying…';

  @override
  String get settingsSyncDelayed =>
      'Changes were saved, but realtime data has not synchronized yet. The app will keep waiting to avoid a duplicate command.';

  @override
  String get historySearch => 'Search transcripts or translations';

  @override
  String get playAudio => 'Play audio';

  @override
  String get forgotPassword => 'Forgot password';

  @override
  String get resetPassword => 'Send password reset email';

  @override
  String get resetPasswordShort => 'Reset password';

  @override
  String get resetSent =>
      'A password reset email was sent if the account exists.';

  @override
  String get linked => 'Linked';

  @override
  String get notLinked => 'Not linked';

  @override
  String get linkGoogle => 'Link Google';

  @override
  String get usage => 'Usage';

  @override
  String get plans => 'Plans';

  @override
  String get changePlan => 'Change plan';

  @override
  String get collapse => 'Collapse';

  @override
  String get seconds => 'seconds';

  @override
  String get devices => 'Devices and stations';

  @override
  String get confirmRevoke => 'Confirm revoke';

  @override
  String get revoke => 'Revoke';

  @override
  String get confirmRemoveStation => 'Remove Station?';

  @override
  String get removeStation => 'Remove Station';

  @override
  String removeStationBody(Object name) {
    return 'Remove $name from this account? The Station will stop and its QR label can be scanned by another account.';
  }

  @override
  String get errorStationNotPaired =>
      'The Station is not paired with an account. Scan its QR label.';

  @override
  String get errorStationRevoked =>
      'The Station is locked. An administrator must release it before it can be paired again.';

  @override
  String get errorStationLimitReached =>
      'This account has reached its Station limit for the current plan.';

  @override
  String get errorActivationInvalid =>
      'The Setup ID or Activation Code is invalid.';

  @override
  String get errorStationAlreadyClaimed =>
      'The Station already belongs to another account.';

  @override
  String get done => 'Completed';

  @override
  String historyRestricted(Object days) {
    return 'Recent results are limited by your plan. Full history unlocks after $days day(s).';
  }

  @override
  String get errorConnectionTimeout =>
      'Cannot connect to PRANA API. On a physical phone, make sure API_URL is not 10.0.2.2.';

  @override
  String get errorRequestTimeout =>
      'PRANA API took too long to respond. Try again.';

  @override
  String get errorApiUnreachable =>
      'PRANA API is unreachable. Check the network and server address.';

  @override
  String get errorRequestFailed =>
      'The request could not be completed. Try again.';

  @override
  String processingRetrying(Object attempt) {
    return 'The server is busy, retrying ($attempt/3)…';
  }

  @override
  String get speakTranslation => 'Speak translation';

  @override
  String get stopSpeaking => 'Stop speaking';

  @override
  String get ttsLanguageUnavailable =>
      'This phone has no voice for that language. Install Text-to-Speech data in Android settings.';

  @override
  String get ttsPlaybackError =>
      'Speech playback failed. Check the phone Text-to-Speech engine.';

  @override
  String get countryLanguageUnavailable =>
      'Only an English interface is currently available for this country.';

  @override
  String get darkMode => 'Dark mode';

  @override
  String get darkModeHint => 'Use the dark appearance throughout the app';

  @override
  String get liveStartCapture => 'START CAPTURE';

  @override
  String get liveStopCapture => 'STOP CAPTURE';

  @override
  String get liveChannel => 'Channel';

  @override
  String get liveTransmission => 'Live transmission';

  @override
  String get simulatedShort => 'SIM';

  @override
  String get errorPairingInvalid =>
      'The Pairing ID or temporary code is incorrect.';

  @override
  String get errorPairingExpired =>
      'This pairing code has expired. Create a new one on the Station.';

  @override
  String get errorPairingUsed => 'This pairing code has already been used.';

  @override
  String get errorRateLimited =>
      'Too many attempts. Please wait a moment and try again.';

  @override
  String get errorStationOffline =>
      'The Station is offline. Check its connection and try again.';

  @override
  String get errorAudioDeviceUnavailable =>
      'The selected audio device is not available on the Station.';

  @override
  String get errorSubscriptionInactive =>
      'Your plan is not active. Check your account.';

  @override
  String get errorEmailNotVerified => 'Verify your email before continuing.';

  @override
  String get errorPlanUnavailable => 'This plan is not available yet.';

  @override
  String get errorHistoryLocked =>
      'This day is outside your plan\'s history window.';

  @override
  String get errorServiceUnavailable =>
      'The translation service is temporarily unavailable. Try again later.';

  @override
  String get errorStationProcessing =>
      'The Station could not process the latest audio.';

  @override
  String get errorSegmentFailed => 'This segment could not be translated.';

  @override
  String get loadFailedTitle => 'Couldn\'t load data';
}
