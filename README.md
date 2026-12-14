<p align="center">
  <img src="apps/android/assets/logo_lockup.png" alt="PRANA ELEX" width="320">
</p>

<h1 align="center">CommNav Module</h1>

<p align="center">
  Thu thoại VHF hàng hải, chép lời và dịch qua Cloud, xem trên app Android.
</p>

<p align="center">
  <a href="https://github.com/VQ-Vinh/VHF/actions/workflows/ci.yml"><img src="https://github.com/VQ-Vinh/VHF/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/VQ-Vinh/VHF/releases/latest"><img src="https://img.shields.io/github/v/release/VQ-Vinh/VHF?display_name=tag&amp;sort=semver" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-Raspberry%20Pi%20%7C%20Windows%20%7C%20Android-0A66C2" alt="Platforms: Raspberry Pi, Windows and Android">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Flutter-3.44%2B-02569B?logo=flutter&amp;logoColor=white" alt="Flutter 3.44+">
</p>

## Tổng quan

CommNav Module là module VHF trong hệ thống của Ulmo. Một máy Raspberry Pi đặt
trên tàu (gọi là Station) lấy audio từ ngõ loa ngoài của máy VHF, cắt thành từng
đoạn thoại và gửi lên CommNav API. API chép lời, dịch sang ngôn ngữ đích rồi trả
kết quả về app Android PRANA ELEX. Người dùng xem bản dịch trực tiếp, nghe lại
audio, xem lịch sử và bật/tắt thu từ xa.

Station và điện thoại chỉ cần ra được Internet, không cần chung mạng LAN hay mở
port vào. Khóa Cloud, prompt AI và quyền truy cập dữ liệu đều nằm ở backend,
không nằm trên Station hay app.

Tên sản phẩm đã đổi thành CommNav Module, nhưng app (PRANA ELEX), gói
`prana-elex`, service `prana-station` và package `prana_core` vẫn giữ tên cũ.

```mermaid
flowchart LR
    RADIO[Máy VHF] -->|ngõ loa ngoài| SC[USB SoundCard]
    SC --> ST[Station trên Raspberry Pi]
    ST <-->|HTTPS có ký| API[CommNav API]
    API --> AI[Chép lời + dịch]
    API <--> DATA[(Trạng thái, lịch sử, audio)]
    APP[App Android] <-->|Điều khiển, live, lịch sử| API
```

## Cài đặt cho người dùng

1. Tải APK và file checksum ở [GitHub Releases](https://github.com/VQ-Vinh/VHF/releases).
2. Trên Raspberry Pi 4B chạy Raspberry Pi OS Bookworm ARM64, cắm mạng và USB
   SoundCard rồi cài Station:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/VQ-Vinh/VHF/main/install.sh | sudo bash
   ```

3. Đăng nhập app PRANA ELEX, quét mã QR installer in ra, rồi chọn đúng thiết bị
   thu trong Cài đặt Station.

Không nhân bản thẻ nhớ Pi đã cài xong. Mỗi Station có `station_id` và khóa
Ed25519 riêng.

Chi tiết xem [Getting Started](docs/getting-started.md) và
[Hướng dẫn sử dụng](docs/user-guide.md).

## Tích hợp vào UlmoOS / Matrix OS

[docs/operations/os-integration.md](docs/operations/os-integration.md) mô tả
cách đưa gói Station vào image UlmoOS (CM4), cách provision từng board và định
dạng file JSON kết quả mà module Matrix OS đọc (mục 7).

## Phát triển

Setup trên Windows:

```powershell
git clone https://github.com/VQ-Vinh/VHF.git
cd VHF
.\scripts\setup\setup.bat
.\enable_station_api.bat
```

Thêm `-WithMobile` để chạy kèm Android Emulator. Chế độ Cloud không cần Google
Cloud CLI hay ADC; chỉ khi chạy backend local mới cần, xem
[Backend local](docs/getting-started.md#backend-local).

Muốn xem giao diện app trên trình duyệt mà không cần Emulator thì chạy
`.\run\_android\_preview.bat` rồi mở <http://127.0.0.1:8876> (dữ liệu demo).
Xem thêm [Web UI Preview](docs/android-web-preview.md).

### Test

Mỗi nhóm test cần environment riêng, chạy chung một lệnh sẽ lỗi import. Từ thư
mục gốc:

```powershell
# Core, Station, packaging, conventions
.\.venv\dev\Scripts\python.exe -m pytest tests/core tests/linux tests/packaging tests/conventions

# Windows
.\.venv\dev\Scripts\python.exe -m pytest tests/windows

# API và Admin
.\.venv\backend\Scripts\python.exe -m pytest tests/api tests/admin
```

```powershell
cd apps\android
flutter analyze
flutter test
```

PR phải qua check `CI / gate`. Không cần build APK sau mỗi lần sửa UI, chỉ build
khi kiểm tra release hoặc lỗi chỉ thấy trên máy thật.

## Cấu trúc thư mục

| Thư mục | Nội dung |
| --- | --- |
| `apps/linux/` | Station trên Raspberry Pi, thu bằng ALSA/`arecord` |
| `apps/windows/` | Operator Console và Station chạy trên Windows (WASAPI) |
| `apps/android/` | App Flutter (chỉ Android) |
| `packages/prana_core/` | Pipeline, VAD, lưu trữ và giao thức Station dùng chung |
| `services/prana_api/` | API công khai (FastAPI) |
| `services/prana_admin/` | Trang Admin, bảo vệ bằng Google IAP |
| `infra/terraform/` | Hạ tầng Google Cloud và Firebase rules |
| `hardware/vhf-rx-interface/` | Mạch giao tiếp VHF → USB SoundCard (KiCad) |
| `tests/` | Test theo core, nền tảng, service, packaging và quy ước repo |
| `docs/` | Kiến trúc, vận hành, kiểm thử, sơ đồ, báo cáo Word và catalog |

## Tài liệu

| Chủ đề | Tài liệu |
| --- | --- |
| Cài đặt, chạy local, build, log | [Getting Started](docs/getting-started.md) |
| Ghép Station, thu RX, xem lịch sử | [Hướng dẫn sử dụng](docs/user-guide.md) |
| USB SoundCard, ALSA, lỗi hay gặp | [Troubleshooting](docs/troubleshooting.md) |
| Tích hợp UlmoOS và đầu ra cho Matrix OS | [Tích hợp OS](docs/operations/os-integration.md) |
| Ranh giới module | [Code Boundaries](docs/architecture/code-boundaries.md) |
| Android, Cloud và Station | [Android & Station](docs/architecture/android-station.md) |
| Luồng dữ liệu lúc chạy | [Runtime Dataflow](docs/architecture/runtime-dataflow.md) |
| Operator Console | [Operator Console](docs/architecture/operator-console.md) |
| CI/CD và môi trường | [CI/CD](docs/operations/cicd.md) |
| Kiểm thử hệ thống trên staging | [Staging E2E](docs/testing/staging-e2e-guide.md) |
| Sơ đồ kết nối và đi dây | [Sơ đồ](docs/diagrams/README.md) |
| Mạch line out tự thiết kế | [Đánh giá khả thi](docs/hardware/line-out-pcb-feasibility.md) |
| Báo cáo kỹ thuật cho Ulmo, catalog | [Báo cáo Word](docs/word/README.md), [Catalog](docs/brochure/README.md) |

## Đóng góp

- Không commit service-account JSON, private key, token, signing key, Terraform
  state hay config Android thật.
- Commit theo Conventional Commits, ví dụ `feat(rx): ...`, `fix(linux): ...`,
  `docs: ...`.
- Sửa trong đúng package, thêm test hồi quy đi kèm và không bỏ qua CI gate.
- Đọc [AGENTS.md](AGENTS.md) trước khi đổi kiến trúc hoặc quy trình release.

Repo chưa có file `LICENSE`. Không dùng hay phân phối code ngoài phạm vi chủ sở
hữu đã cho phép.
