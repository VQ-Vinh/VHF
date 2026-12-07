# Kiến trúc Android và Station

> **Phạm vi hiện tại:** Hệ thống chỉ thu (RX): Station thu audio VHF, Cloud
> nhận dạng/dịch, Android hiển thị Live và History. TX đã được gỡ khỏi sản phẩm
> vì luật hàng hải không cho can thiệp vào mạch phát của máy VHF; Station không
> có audio output ra radio và không nối mạch PTT.

## Tổng quan

PRANA ELEX gồm bốn vùng chạy độc lập:

```mermaid
flowchart LR
    APP[Android App] -->|Firebase ID token| API[Cloud PRANA API]
    ST[Station Windows/Linux/Pi] -->|Ed25519 signed request| API
    API --> DB[(Firestore)]
    API --> STORE[(Cloud Storage)]
    API --> AI[Gemini]
    ADMIN[Web Admin] -->|IAP + allowlist| ADMINSVC[Admin service]
    ADMINSVC --> DB

    VHF[VHF RX audio] --> ST
```

- Android là client đăng nhập của người dùng, dùng Firebase Authentication.
- Station không giữ Firebase token; mỗi Station có khóa Ed25519 độc lập.
- PRANA API là đường ghi duy nhất cho Android và Station.
- Android chỉ đọc projection Station của chính chủ sở hữu.
- Web Admin là dịch vụ riêng, được bảo vệ bởi IAP, allowlist và CSRF.
- Android và Station chỉ cần Internet, không cần cùng LAN hoặc inbound port.
- Khách hàng không cần Google Cloud CLI, ADC hoặc quyền IAM.

## Android App

### Điều hướng và trạng thái Station

`GoRouter` chuyển người chưa đăng nhập tới `/sign-in`. Người đã đăng nhập có
route Station list, pairing/activation, Live, History, Station settings và
Account Center. Route `/stations/:id/live` vẫn là màn vận hành chính.

Riverpod quản lý auth, Station projection, health, account, entitlement và Live
results. `LiveController` quản lý desired state RX; widget không tự thực hiện timer,
network hoặc business transition.

Android coi Station offline nếu heartbeat quá hạn. Desired state được hiển thị
ở trạng thái chờ cho đến khi `observed_generation` bắt kịp generation mới nhất.

### Màn Live

Live chỉ phục vụ RX. Header của Live hiển thị trạng thái Station, trạng thái
API READY/OFFLINE và đồng hồ UTC; nội dung bên dưới là một cột Live
Translations. Không có dock thu âm, nút giữ để nói hay màn review.

### Xác thực, tài khoản và pairing

App hỗ trợ Email/Password, Google, xác minh email và quên mật khẩu. Firebase ID
token được gắn vào mọi user request tới PRANA API. Account Center tổng hợp
account, usage, plan, devices và Stations.

Luồng activation cố định dùng Setup ID và activation code trên nhãn QR; QR
không chứa private key. Claim đầu tiên gán owner, scan lại bởi cùng owner là
idempotent. Pairing code tạm thời vẫn được giữ để tương thích.

Gỡ Station dừng desired state, bỏ owner khỏi registry và cho phép tài khoản khác
claim lại tem QR. Lịch sử của owner cũ không chuyển sang owner mới. Transfer
trực tiếp giữa owner chỉ thực hiện trong Web Admin có audit.

## RX pipeline

### Điều khiển và heartbeat

Start/Stop bật hoặc tắt Station runtime. Khi running, RX capture được phép chạy.
Station poll desired state, gửi heartbeat và
dùng generation counter để áp dụng latest-wins cho Start/Stop, target language
và cấu hình audio.

Heartbeat báo trạng thái RX: `capture_state`, session, sequence, input device
và processing error.

### Xử lý segment

Station thu input audio, VAD tách segment và enqueue `SegmentJob`. Job snapshot
target language ngay lúc enqueue; lần xử lý đầu, network retry và manual retry
đều dùng target của job thay vì đọc config dùng chung.

Station gửi WAV bằng request ký Ed25519. API xác định owner rồi kiểm tra chữ ký,
timestamp, nonce, idempotency, WAV, quota và concurrency. Gemini nhận dạng,
phục hồi transcript và dịch. Kết quả được archive và publish vào Station result
projection.

Language code được normalize theo base code (`VI`, `vi-VN`, `vi_VN` đều là
`vi`). Nếu detected language trùng target, backend dùng transcript đã phục hồi
làm translation thay vì chấp nhận model tự dịch sang ngôn ngữ khác.

### RX playback trên Android

Live App poll result mới và chỉ render log của ngày local hiện tại. Auto-play và
nút loa dùng cùng quy tắc:

- source khác target: TTS trường translation theo target locale;
- source trùng target: tải và phát WAV nguồn;
- WAV nguồn lỗi/không tồn tại: fallback TTS transcript theo detected locale.

Playback dừng khi App background, logout, đổi Station hoặc người dùng tắt auto
audio. Polling/rebuild không tự phát lại log cũ.

## Lưu trữ RX

Dữ liệu mới trên Station dùng cấu trúc:

```text
VHF_Storage/
└── RX/
    ├── audio/YYYY/MM/DD/
    └── results/YYYY/MM/DD/
```

RX dùng logical stem `YYYYMMDD_HHMMSS_####`. Dữ liệu legacy ở layout cũ hoặc tên UUID vẫn đọc được và không
bắt buộc migration.

Trên GCS, backend lưu RX của mỗi trạm trong một `station_folder`
(tên trạm slugify + 8 ký tự đầu station id, ví dụ `VINH_0f90cd8e`):

```text
VHF-Storage/{station_folder}/
└── RX/
    ├── audio/YYYY/MM/DD/
    └── result/YYYY/MM/DD/
```

Cloud archive không đưa object path ra public API. Audio History được stream
qua endpoint có xác thực và ownership check. Retention hiện hành áp dụng cho
dữ liệu mới.


### Múi giờ

Ngày trong đường dẫn lấy theo **múi giờ của chủ sở hữu trạm**, chọn qua Quốc gia
trong Account Center (`PATCH /v1/me`, danh sách từ `GET /v1/countries`). Backend
lưu tên IANA trên user document và đẩy xuống từng trạm qua
`desired_state.timezone`; trạm mới claim được seed ngay lúc claim. Chưa chọn
Quốc gia thì dùng `PRANA_API_DEFAULT_TIMEZONE` (mặc định `UTC`) — đúng bằng hành
vi trước đây.

**Tên file là nguồn sự thật cho ngày.** Station sinh tên file rồi backend parse
ra đường dẫn GCS. Chiều này là một chiều, nên thư mục trên Pi và prefix trên GCS luôn
khớp nhau kể cả khi Station và backend chạy phiên bản khác nhau — không cần
deploy đồng bộ.

Timestamp ghi vào Firestore vẫn luôn là UTC; chỉ chuỗi `YYYYMMDD_HHMMSS` trong
tên file và `YYYY/MM/DD` trong đường dẫn đi theo múi giờ người dùng. Các endpoint
History nhận thêm query `timezone` (tên IANA) bên cạnh `timezone_offset_minutes`
cũ; ưu tiên tên IANA vì offset cố định gom sai ngày quanh mốc đổi giờ DST.
Heartbeat báo `active_timezone` để phát hiện trạm chưa áp dụng.

## History

Route `/stations/:id/history` và nút History được giữ nguyên. Màn hình chỉ hiển
thị RX: ngày, search và transcript/translation, theo timezone và
`history_past_days` của gói.

## Public API và ranh giới tin cậy

Không còn route `/tx/*`; client cũ gọi chúng nhận 404.
Station endpoint dùng Ed25519. User endpoint dùng Firebase Authentication, active-account check và ownership.
Không endpoint History/list nào trả Cloud object path.

Firestore Rules chỉ cho owner đọc projection và chặn client write. API/Admin SDK
dùng IAM. Private collections giữ station registry, nonce/idempotency và
counter filename.

## Web Admin và vận hành

Web Admin giữ Dashboard, Users, Plans, Stations và Audit. Station detail hiển
thị runtime/generation và các lỗi runtime cần thiết; mutation được bảo vệ bằng
IAP, allowlist, CSRF và transaction/batch cùng audit.

Khách hàng chạy Station Windows bằng `enable_station_api.bat`; mặc định dùng
Cloud API và không yêu cầu `gcloud`/ADC. `-LocalApi` chỉ dành cho developer.
Linux/Pi dùng ALSA/`arecord` cho RX và không điều khiển GPIO nào.

Kịch bản kiểm thử tương ứng nằm tại
[android-web-admin-scenarios.md](../testing/android-web-admin-scenarios.md).
Hướng dẫn staging nằm tại [staging-e2e-guide.md](../testing/staging-e2e-guide.md).
