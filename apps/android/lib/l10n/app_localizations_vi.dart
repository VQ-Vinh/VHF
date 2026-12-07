// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Vietnamese (`vi`).
class AppLocalizationsVi extends AppLocalizations {
  AppLocalizationsVi([String locale = 'vi']) : super(locale);

  @override
  String get moduleDevices => 'Thiết bị';

  @override
  String get stationUnavailable => 'Station không còn khả dụng';

  @override
  String get position => 'Vị trí';

  @override
  String get stationOnline => 'Station Online';

  @override
  String get stationOffline => 'Station Offline';

  @override
  String get start => 'Bắt đầu';

  @override
  String get stop => 'Dừng';

  @override
  String get starting => 'Đang bật…';

  @override
  String get stopping => 'Đang dừng…';

  @override
  String get waiting => 'Đang chờ trạm';

  @override
  String get history => 'Lịch sử';

  @override
  String get enableLiveAudio => 'Bật tự động phát âm thanh';

  @override
  String get disableLiveAudio => 'Tắt tự động phát âm thanh';

  @override
  String get rxHeard => 'Nghe được';

  @override
  String get rxTranslateTo => 'Dịch sang';

  @override
  String get detecting => 'Đang phát hiện';

  @override
  String get translations => 'Bản dịch trực tiếp';

  @override
  String get emptyTitle => 'Đang chờ tín hiệu thoại';

  @override
  String get emptyBody => 'Bắt đầu thu để nhận transcript và bản dịch.';

  @override
  String get retry => 'Thử lại';

  @override
  String get rxAudioInputNotFound =>
      'Không tìm thấy USB SoundCard đầu vào. Hãy kết nối thiết bị rồi thử lại.';

  @override
  String get rxStartFailed => 'Station không thể khởi động RX.';

  @override
  String get rxControlTaken =>
      'Một người vận hành từ xa đã chiếm quyền điều khiển Station này.';

  @override
  String stationRemotelyControlled(Object controller) {
    return '$controller đang điều khiển Station này. Các nút điều khiển bị khoá cho tới khi họ nhả quyền.';
  }

  @override
  String get offline => 'Offline quá 15 giây';

  @override
  String get apiReady => 'API READY';

  @override
  String get apiError => 'API ERROR';

  @override
  String get quotaNear => 'Bạn sắp sử dụng hết thời lượng của gói.';

  @override
  String get quotaExhausted => 'Đã sử dụng hết thời lượng của gói.';

  @override
  String get settings => 'Cài đặt';

  @override
  String get uiLanguage => 'Ngôn ngữ giao diện';

  @override
  String get country => 'Quốc gia';

  @override
  String get countryNotSet => 'Chưa chọn';

  @override
  String get countrySearchHint => 'Tìm quốc gia';

  @override
  String get selectCountry => 'Chọn quốc gia';

  @override
  String get selectTimezone => 'Chọn múi giờ';

  @override
  String get countryChangeNotice =>
      'Bản ghi mới sẽ được lưu theo ngày của múi giờ này.';

  @override
  String get stations => 'Trạm của tôi';

  @override
  String get account => 'Tài khoản';

  @override
  String get pairStation => 'Ghép trạm';

  @override
  String get noStation => 'Chưa có trạm';

  @override
  String get noStationBody =>
      'Quét tem QR trên thiết bị hoặc dùng mã tạm thời để ghép trạm.';

  @override
  String get signIn => 'Đăng nhập';

  @override
  String get signUp => 'Đăng ký';

  @override
  String get signingIn => 'Đang xử lý...';

  @override
  String get password => 'Mật khẩu';

  @override
  String get confirmPassword => 'Nhập lại mật khẩu';

  @override
  String get showPassword => 'Hiện mật khẩu';

  @override
  String get hidePassword => 'Ẩn mật khẩu';

  @override
  String get google => 'Tiếp tục với Google';

  @override
  String get googleSignUp => 'Đăng ký bằng Google';

  @override
  String get createAccount => 'Tạo tài khoản';

  @override
  String get authEmailRequired => 'Vui lòng nhập email.';

  @override
  String get authInvalidEmail => 'Email không đúng định dạng.';

  @override
  String get authPasswordRequired => 'Vui lòng nhập mật khẩu.';

  @override
  String get authPasswordRequirements =>
      'Mật khẩu phải có ít nhất 6 ký tự, gồm chữ hoa, chữ cái và chữ số.';

  @override
  String get authConfirmRequired => 'Vui lòng nhập lại mật khẩu.';

  @override
  String get authPasswordMismatch => 'Mật khẩu nhập lại không khớp.';

  @override
  String get authInvalidCredentials => 'Email hoặc mật khẩu không đúng.';

  @override
  String get authEmailInUse => 'Email này đã được sử dụng.';

  @override
  String get authWeakPassword => 'Mật khẩu chưa đủ mạnh.';

  @override
  String get authUserDisabled => 'Tài khoản này đã bị khóa.';

  @override
  String get authTooManyRequests =>
      'Có quá nhiều yêu cầu. Vui lòng thử lại sau.';

  @override
  String get authNetworkError => 'Không thể kết nối. Hãy kiểm tra mạng.';

  @override
  String get authGoogleError => 'Không thể đăng nhập bằng Google.';

  @override
  String get authUnknownError => 'Không thể xác thực. Vui lòng thử lại.';

  @override
  String get verifyEmailTitle => 'Xác minh email';

  @override
  String verifyEmailBody(Object email) {
    return 'Chúng tôi đã gửi liên kết xác minh đến $email. Hãy mở email trước khi tiếp tục.';
  }

  @override
  String get verificationCheck => 'Tôi đã xác minh';

  @override
  String get verificationStillPending => 'Email vẫn chưa được xác minh.';

  @override
  String get verificationResent => 'Đã gửi lại email xác minh.';

  @override
  String verificationResendWait(Object seconds) {
    return 'Gửi lại sau $seconds giây';
  }

  @override
  String get confirmSignOut => 'Đăng xuất?';

  @override
  String get confirmSignOutBody =>
      'Bạn có chắc muốn đăng xuất khỏi PRANA ELEX?';

  @override
  String get tagline => 'Theo dõi và điều khiển trạm VHF của bạn.';

  @override
  String get accountPlan => 'Tài khoản và gói';

  @override
  String get signOut => 'Đăng xuất';

  @override
  String get emailVerified => 'Email đã xác minh';

  @override
  String get emailUnverified => 'Email chưa xác minh';

  @override
  String get resendVerification => 'Gửi lại email xác minh';

  @override
  String get deviceLabel => 'Tem thiết bị';

  @override
  String get temporaryCode => 'Mã tạm thời';

  @override
  String get scanQr => 'Mở camera quét QR';

  @override
  String get close => 'Đóng';

  @override
  String get loadStationError => 'Không tải được trạm';

  @override
  String get noHistoryDays => 'Chưa có lịch sử dịch';

  @override
  String get noHistoryDaysBody => 'Các ngày có bản dịch sẽ xuất hiện tại đây.';

  @override
  String historyDayTitle(Object date) {
    return 'Ngày $date';
  }

  @override
  String historyDaySummary(Object count, Object range) {
    return '$count log • $range';
  }

  @override
  String get syncing => 'Đang đồng bộ';

  @override
  String get connectStation => 'Kết nối PRANA Station';

  @override
  String get labelHelp =>
      'Quét tem QR cố định được dán trên Raspberry Pi hoặc Laptop.';

  @override
  String get temporaryHelp =>
      'Dùng mã tạm thời do Laptop hoặc station cũ tạo ra.';

  @override
  String get activationHelp => '16 ký tự, tự động chia thành 4 nhóm';

  @override
  String get stationMissing => 'Trạm không còn tồn tại';

  @override
  String get realtimeError => 'Mất kết nối realtime';

  @override
  String get invalidPairingQr => 'QR này không phải mã ghép PRANA ELEX.';

  @override
  String get invalidActivation =>
      'Nhập Setup ID 10 ký tự và Activation Code 16 ký tự.';

  @override
  String get invalidTemporaryPairing =>
      'Nhập Pairing ID và mã tạm thời 8 ký tự.';

  @override
  String get stationSettings => 'Cài đặt trạm';

  @override
  String get captureMode => 'Chế độ thu';

  @override
  String get audioDevice => 'Thiết bị âm thanh';

  @override
  String get refreshDevices => 'Quét lại thiết bị';

  @override
  String get deviceScanChanged => 'Đã cập nhật danh sách thiết bị.';

  @override
  String get deviceScanUnchanged => 'Đã quét xong, danh sách không thay đổi.';

  @override
  String get deviceScanTimeout =>
      'Station chưa phản hồi kết quả quét. Hãy kiểm tra kết nối.';

  @override
  String get audioSource => 'Nguồn thu';

  @override
  String get stationInformation => 'Thông tin Station';

  @override
  String get stationCode => 'Mã trạm';

  @override
  String get stationCodeHint =>
      'Gửi mã này cho nhà sản xuất khi cần trích xuất ghi âm.';

  @override
  String get stationCodeCopied => 'Đã chép mã trạm';

  @override
  String get copy => 'Chép';

  @override
  String get storagePath => 'Thư mục lưu trên Station';

  @override
  String get activeCapture => 'Cấu hình đang hoạt động';

  @override
  String get lastDeviceScan => 'Lần quét thiết bị gần nhất';

  @override
  String get capabilitiesUnavailable =>
      'Station chưa gửi danh sách thiết bị âm thanh.';

  @override
  String get save => 'Lưu thay đổi';

  @override
  String get savingChanges => 'Đang lưu…';

  @override
  String get applyingChanges => 'Đang áp dụng…';

  @override
  String get settingsSyncDelayed =>
      'Đã lưu thay đổi nhưng dữ liệu realtime chưa đồng bộ. Ứng dụng sẽ tiếp tục chờ để tránh gửi lệnh trùng.';

  @override
  String get historySearch => 'Tìm nội dung hoặc bản dịch';

  @override
  String get playAudio => 'Phát âm thanh';

  @override
  String get forgotPassword => 'Quên mật khẩu';

  @override
  String get resetPassword => 'Gửi email đặt lại mật khẩu';

  @override
  String get resetPasswordShort => 'Đặt lại mật khẩu';

  @override
  String get resetSent =>
      'Đã gửi email đặt lại mật khẩu nếu tài khoản tồn tại.';

  @override
  String get linked => 'Đã liên kết';

  @override
  String get notLinked => 'Chưa liên kết';

  @override
  String get linkGoogle => 'Liên kết Google';

  @override
  String get usage => 'Mức sử dụng';

  @override
  String get plans => 'Gói dịch vụ';

  @override
  String get changePlan => 'Đổi gói';

  @override
  String get collapse => 'Thu gọn';

  @override
  String get seconds => 'giây';

  @override
  String get devices => 'Thiết bị và trạm';

  @override
  String get confirmRevoke => 'Xác nhận thu hồi';

  @override
  String get revoke => 'Thu hồi';

  @override
  String get confirmRemoveStation => 'Gỡ Station?';

  @override
  String get removeStation => 'Gỡ Station';

  @override
  String removeStationBody(Object name) {
    return 'Gỡ $name khỏi tài khoản này? Station sẽ dừng và tem QR có thể được tài khoản khác quét để ghép lại.';
  }

  @override
  String get errorStationNotPaired =>
      'Station chưa được ghép với tài khoản. Hãy quét tem QR.';

  @override
  String get errorStationRevoked =>
      'Station đã bị khóa. Quản trị viên cần gỡ Station để cho phép ghép lại.';

  @override
  String get errorStationLimitReached =>
      'Tài khoản đã đạt giới hạn số Station của gói hiện tại.';

  @override
  String get errorActivationInvalid =>
      'Setup ID hoặc Activation Code không hợp lệ.';

  @override
  String get errorStationAlreadyClaimed =>
      'Station đang thuộc một tài khoản khác.';

  @override
  String get done => 'Đã hoàn tất';

  @override
  String historyRestricted(Object days) {
    return 'Kết quả mới được giới hạn theo gói. Toàn bộ lịch sử sẽ mở khóa sau $days ngày.';
  }

  @override
  String get errorConnectionTimeout =>
      'Không thể kết nối PRANA API. Nếu dùng điện thoại thật, hãy kiểm tra API_URL không còn là 10.0.2.2.';

  @override
  String get errorRequestTimeout => 'PRANA API phản hồi quá chậm. Hãy thử lại.';

  @override
  String get errorApiUnreachable =>
      'Không thể truy cập PRANA API. Kiểm tra mạng và địa chỉ máy chủ.';

  @override
  String get errorRequestFailed => 'Không thể thực hiện yêu cầu. Hãy thử lại.';

  @override
  String processingRetrying(Object attempt) {
    return 'Máy chủ đang bận, đang thử lại ($attempt/3)…';
  }

  @override
  String get speakTranslation => 'Nghe bản dịch';

  @override
  String get stopSpeaking => 'Dừng phát';

  @override
  String get ttsLanguageUnavailable =>
      'Điện thoại chưa có giọng đọc cho ngôn ngữ này. Hãy cài dữ liệu Text-to-Speech trong Cài đặt Android.';

  @override
  String get ttsPlaybackError =>
      'Không thể phát giọng nói. Hãy kiểm tra công cụ Text-to-Speech của điện thoại.';

  @override
  String get countryLanguageUnavailable =>
      'Hiện chỉ có giao diện tiếng Anh cho quốc gia này.';

  @override
  String get darkMode => 'Chế độ tối';

  @override
  String get darkModeHint => 'Dùng giao diện tối trong toàn bộ ứng dụng';

  @override
  String get liveStartCapture => 'BẮT ĐẦU THU';

  @override
  String get liveStopCapture => 'DỪNG THU';

  @override
  String get liveChannel => 'Kênh';

  @override
  String get liveTransmission => 'Truyền trực tiếp';

  @override
  String get simulatedShort => 'MÔ PHỎNG';

  @override
  String get errorPairingInvalid => 'Pairing ID hoặc mã tạm thời không đúng.';

  @override
  String get errorPairingExpired =>
      'Mã ghép đã hết hạn. Hãy tạo mã mới trên Station.';

  @override
  String get errorPairingUsed => 'Mã ghép này đã được sử dụng.';

  @override
  String get errorRateLimited =>
      'Bạn đã thử quá nhiều lần. Vui lòng đợi một lát rồi thử lại.';

  @override
  String get errorStationOffline =>
      'Station đang offline. Hãy kiểm tra kết nối rồi thử lại.';

  @override
  String get errorAudioDeviceUnavailable =>
      'Thiết bị âm thanh đã chọn không khả dụng trên Station.';

  @override
  String get errorSubscriptionInactive =>
      'Gói dịch vụ chưa hoạt động. Hãy kiểm tra tài khoản.';

  @override
  String get errorEmailNotVerified => 'Hãy xác minh email trước khi tiếp tục.';

  @override
  String get errorPlanUnavailable => 'Gói này hiện chưa khả dụng.';

  @override
  String get errorHistoryLocked =>
      'Ngày này nằm ngoài thời hạn lịch sử của gói.';

  @override
  String get errorServiceUnavailable =>
      'Dịch vụ dịch tạm thời không khả dụng. Vui lòng thử lại sau.';

  @override
  String get errorStationProcessing =>
      'Station không xử lý được đoạn âm thanh gần nhất.';

  @override
  String get errorSegmentFailed => 'Không dịch được đoạn này.';

  @override
  String get loadFailedTitle => 'Không tải được dữ liệu';
}
