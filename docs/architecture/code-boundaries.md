# Kiến trúc PRANA ELEX

PRANA ELEX là monorepo gồm ba ứng dụng nền tảng, một core Python dùng chung và
hai dịch vụ Cloud Run. Ứng dụng Flutter chỉ nhắm Android.

## Ranh giới mã nguồn

```text
apps/windows      Qt Operator Console + Windows Station + WASAPI + Credential Manager
apps/linux        Raspberry Pi Station headless + ALSA/arecord
apps/android      Flutter UI, Firebase Auth và Firestore realtime
       │
       └──────────── packages/prana_core
                     pipeline, VAD, API client, station protocol, storage

services/prana_api       Firebase-authenticated/station-signed public API
                         (+ router /v1/operator/* cho Console)
services/prana_admin     IAP-protected operator application
                         (sở hữu/billing; cố ý mù với transcript)
infra                    Firebase Rules và Terraform
```

`prana_core` không import app nền tảng, GUI toolkit hoặc audio implementation.
`prana_core/console/` là tầng client của Operator Console (models, transport,
polling và máy trạng thái lệnh) và cũng tuân thủ ranh giới đó: không Qt.
Core nhận `AudioBackend` và `CredentialStore` qua composition root của Windows
hoặc Linux. Windows chứa toàn bộ Qt UI; Linux không cài hoặc đóng gói PySide6,
qasync hay qtawesome.

## Runtime

- Windows Desktop là Operator Console: Firebase user session cộng cờ
  `fleet_operator` trên `users/{uid}`. Nó không chạy pipeline RX cục bộ và
  không dùng micro. Console **chỉ dùng REST** và không bao giờ đọc
  Firestore trực tiếp, vì rules từ chối mọi read ngoài `users/{uid}` của chính
  nó — xem [operator-console.md](operator-console.md).
- Windows Station và Linux Station không giữ Firebase user session; chúng dùng
  Ed25519 station identity, poll desired state và gửi heartbeat/audio tới API.
- Android dùng REST cho mutation, Live/History và Firestore projection cho
  trạng thái Station thuộc owner.
- API/Admin là các deployment độc lập và không import client packages.

Station chỉ thu. Windows RX dùng WASAPI; Raspberry Pi RX dùng ALSA qua tiến
trình `arecord`, không dùng callback PortAudio. TX (phát, PTT) đã được gỡ khỏi
sản phẩm vì luật hàng hải không cho can thiệp vào mạch phát của máy VHF.

### Các lớp của Station RX

Mỗi file một việc, để host khác (ví dụ một service của UlmoOS) dùng lại từng lớp:

| Module | Việc | Phụ thuộc |
| --- | --- | --- |
| `prana_linux/audio/alsa.py` `AlsaArecordBackend` | Đọc PCM từ `arecord -D hw:X,Y` (USB SoundCard), đẩy từng frame cho callback | ALSA; tên cũ `PulseBackend` vẫn import được |
| `prana_core/pipeline/segmenter.py` `SpeechSegmenter` | Gom frame đã phân loại VAD thành đoạn thoại; cắt cứng theo `max_segment_duration_ms` | Chỉ numpy, không thread, không I/O |
| `prana_core/pipeline/orchestrator.py` `PipelineOrchestrator` | Vòng đời RX: capture → VAD → segmenter → hàng đợi → `SegmentProcessor` (lưu WAV, gửi API) | `AudioBackend`, `BackendClient` được truyền vào |
| `prana_core/station/runtime.py` `StationRuntime` | Poll desired state, bật/tắt RX, đổi thiết bị, heartbeat, công bố capability | Orchestrator, `StationApiClient` |

Muốn thay nguồn audio thì viết một `AudioBackend` mới; muốn dùng lại cách cắt
đoạn thoại mà không cần Cloud thì dùng thẳng `SpeechSegmenter`.

Client không chứa service-account JSON và không gọi Vertex AI hoặc Cloud Storage
trực tiếp. Firebase Web API key/OAuth client ID trong Windows hoặc Android là
định danh public; mọi quyền nghiệp vụ vẫn cần Firebase token hoặc station signature.

## Build và môi trường

```text
.venv/dev          Windows/core development và Qt tests
.venv/backend      API/Admin tests
.venv/windows      PyInstaller/Inno Setup
.venv/linux-arm64  PyInstaller/Debian trên Raspberry Pi

build/buildwin/    Windows intermediate files
build/buildlinux/  Linux intermediate files
build/buildapp/    Android/Flutter intermediate files
installers/<platform> distributable artifacts
```

Entrypoint build đang dùng ở root là `build_android_apk.bat` và `buildlinux`.
Logic Windows vẫn nằm trong `apps/windows/` nhưng không có root wrapper trong
giai đoạn tập trung phát triển Android. Generated output,
credential, activation label và runtime storage không được commit.

## Android Station Workspace

Android composition lives in `apps/android/lib/app/di/`. SDK-free contracts/models live in `domain/`, API/Firestore/audio adapters in `data/`, and phone-side RX command/speech lifecycle in `runtime/`. Runtime never imports feature UI. Station pages (Live, History, Settings) observe one selected uid/Station session; remote capture and VAD remain in Python. The app carries VHF only: there is no telemetry, steering or instrument surface.

The [per-file migration and validation record](android-workspace-migration.md) documents ownership and current evidence.
