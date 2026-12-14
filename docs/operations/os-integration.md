# Tích hợp CommNav Module vào UlmoOS

Tài liệu cho người dựng image UlmoOS (`gitlab.com/t5ship/companion_os`, pi-gen
Bookworm arm64 cho Companion Computer CM4). Nội dung gồm: gói cài, service, file
dữ liệu, phần cứng, mạng, cách đưa vào image và định dạng đầu ra cho Matrix OS.

Tên kỹ thuật vẫn giữ như cũ: gói `prana-elex`, service `prana-station`, thư mục
`/var/lib/prana-elex`, app PRANA ELEX.

Gói `.deb` và service đã chạy thật trên Raspberry Pi 4B (Raspberry Pi OS
Bookworm/Trixie). Script cho UlmoOS ở mục 2 và 3 mới là đề xuất, chưa build thử
trong UlmoOS. CM4 cùng chip BCM2711 với Pi 4B nhưng chưa test trên phần cứng của
Ulmo.

## 1. Station trên hệ điều hành

Trên máy, CommNav Module chạy một tiến trình headless tên là Station. Station thu
audio VHF từ USB SoundCard, gửi từng đoạn (có chữ ký) lên CommNav API và nhận lệnh
START/STOP từ app. Không có giao diện trên máy; người dùng điều khiển qua app PRANA
ELEX.

### Gói `.deb`

CI build `prana-elex_<version>_arm64.deb` trong container Raspberry Pi OS Bookworm
và đính kèm vào GitHub Release cùng file `.sha256`. Script đóng gói:
[`apps/linux/packaging/build.sh`](../../apps/linux/packaging/build.sh).

| Đường dẫn | Nội dung |
| --- | --- |
| `/opt/prana-elex/` | Bundle PyInstaller (Python + thư viện), có `config/default.toml` bên trong |
| `/usr/bin/prana-station` | Chạy Station (service gọi lệnh này) |
| `/usr/bin/prana-station-provision` | Tạo danh tính và in QR kích hoạt |
| `/lib/systemd/system/prana-station.service` | Unit systemd |

Gói phụ thuộc (`debian/control.in`) `libasound2`, `libportaudio2`, `libsndfile1`
và `alsa-utils` (cần `arecord`). Bundle link với glibc của Bookworm, nên chạy được
trên Bookworm trở lên và chỉ có bản arm64.

Khi cài, `postinst` tạo user/group hệ thống `prana-elex` và thư mục
`/var/lib/prana-elex` (0750). Nó tạo các nhóm `audio gpio dialout` nếu OS chưa có,
thêm user vào đó, rồi `enable` và `restart` service (các lệnh `systemctl` đều có
`|| true`). Khi gỡ, `postrm` chỉ chạy `daemon-reload` và giữ nguyên dữ liệu lẫn
danh tính.

### Unit systemd

Theo [`prana-station.service`](../../apps/linux/packaging/debian/prana-station.service):

| Thuộc tính | Giá trị |
| --- | --- |
| Chạy với | `User=prana-elex`, `Group=prana-elex`, `SupplementaryGroups=audio gpio dialout` |
| Thư mục làm việc | `WorkingDirectory=/var/lib/prana-elex` |
| Nơi giữ danh tính | `XDG_CONFIG_HOME=/var/lib/prana-elex/.config` |
| Khởi động | `After=network-online.target sound.target`, `WantedBy=multi-user.target` |
| Khi lỗi | `Restart=on-failure`, `RestartSec=5` |
| Hạn chế | `NoNewPrivileges=true`, `PrivateTmp=true` |

Config đặt `data_dir = "."`, nên dữ liệu nằm trong thư mục làm việc, còn danh tính
nằm trong `XDG_CONFIG_HOME`. Lệnh chạy tay (provision, debug) phải dùng đúng hai
giá trị này và user `prana-elex`. Sai một trong ba thì lệnh sẽ tạo ra một Station
khác.

## 2. Đưa vào image UlmoOS

UlmoOS build bằng pi-gen với stage riêng `build/stage-ulmo/` (`00-packages`,
`01-wfb-ng`, `02-rtl8812eu`, `03-ulmo`, `04-slim`). Đề xuất thêm stage con
`05-prana` cài gói `.deb` đã phát hành, chạy sau `04-slim`. Vì chạy sau nên bước
slim không gỡ nhầm thư viện của gói, và không phải thêm gì vào `PROTECTED`.

`build/stage-ulmo/05-prana/00-run.sh` (chạy trên máy build):

```bash
#!/bin/bash -e
# Fetch a pinned CommNav Module release and hand it to the chroot step.
PRANA_VERSION="${PRANA_VERSION:-1.2.2}"
DEB="prana-elex_${PRANA_VERSION}_arm64.deb"
URL="https://github.com/VQ-Vinh/VHF/releases/download/v${PRANA_VERSION}/${DEB}"

install -d files
curl -fsSL -o "files/${DEB}" "${URL}"
curl -fsSL -o "files/${DEB}.sha256" "${URL}.sha256"
( cd files && sha256sum --check "${DEB}.sha256" )

install -m 0644 "files/${DEB}" "${ROOTFS_DIR}/tmp/${DEB}"
echo "PRANA_DEB=/tmp/${DEB}" > "${ROOTFS_DIR}/tmp/prana.env"
```

`build/stage-ulmo/05-prana/01-run-chroot.sh` (chạy trong chroot arm64):

```bash
#!/bin/bash -e
. /tmp/prana.env
export DEBIAN_FRONTEND=noninteractive
apt-get install -y --no-install-recommends "${PRANA_DEB}"
rm -f "${PRANA_DEB}" /tmp/prana.env
systemctl enable prana-station.service
```

Ghi chú:

- Ghim phiên bản bằng `PRANA_VERSION` (có thể đặt trong `build/ulmo.env`), không
  dùng "latest", để lần build sau ra đúng gói đã test.
- Không chép file `.deb` vào `components/`, vì UlmoOS chỉ để source ở đó.
- Trong chroot, lệnh `systemctl restart` của `postinst` sẽ lỗi nhưng đã có
  `|| true`. Service tự chạy ở lần boot đầu.
- Script phải dùng xuống dòng LF theo quy tắc của UlmoOS.

## 3. Provision từng board (không làm lúc build image)

Mỗi Station có `station_id`, khóa Ed25519 và mã kích hoạt riêng. UlmoOS nạp cùng
một image cho nhiều CM4, nên không được chạy `prana-station-provision` trong stage
build, cũng không nhân bản thẻ nhớ/eMMC đã provision. Image chỉ chứa gói; danh tính
tạo trên từng board.

Board chưa provision thì service vẫn chạy. Nó tự tạo danh tính, in mã ghép tạm vào
journal (khoảng 9 phút đổi một lần) và chưa thu RX cho tới khi chủ Station nhận
máy trong app. Provision bằng lệnh dưới đây thì có nhãn QR cố định, tiện cho bàn
giao hơn.

Cách làm hiện tại (admin, qua SSH, board đã có Internet), giống
[`install.sh`](../../install.sh):

```bash
sudo install -d -o prana-elex -g prana-elex -m 0700 /var/lib/prana-elex/label
cd /var/lib/prana-elex && sudo -u prana-elex \
  env XDG_CONFIG_HOME=/var/lib/prana-elex/.config \
  /usr/bin/prana-station-provision --output /var/lib/prana-elex/label
sudo systemctl restart prana-station
```

Lệnh in QR ra terminal và lưu nhãn PNG/SVG vào `/var/lib/prana-elex/label/`. Chủ
Station đăng nhập app PRANA ELEX rồi quét QR. Chạy lại lệnh thì in lại mã cũ, không
tạo Station mới.

Nếu muốn tự động (chưa test): viết một unit oneshot chạy lệnh trên sau
`network-online.target`, có `ConditionPathExists=!/var/lib/prana-elex/label/` và
thử lại khi lỗi mạng. Không nên gộp vào `ulmo-provision`, vì unit đó chạy khi chưa
chắc có mạng mà provision thì phải gọi CommNav API.

## 4. Phần cứng trên CM4

### Audio

- RX thu bằng ALSA qua `arecord -D hw:<card>,<device>`, không dùng PortAudio
  callback. Thiết bị thu chọn trong app, mục Cài đặt Station.
- Với USB SoundCard đang dùng, gain đã kiểm là Mic Capture 18/28 (khoảng +15 dB),
  lưu bằng `alsactl store`. Lúc build image chưa có card nên phải đặt trên từng
  board:

  ```bash
  arecord -l                                   # tìm số card USB
  amixer -c <card> cset name='Mic Capture Volume' 18
  sudo alsactl store <card>
  ```

- UlmoOS tự đăng nhập phiên kiosk X11 của user `user`. Cần kiểm tra trên board thật
  xem phiên đó có chiếm USB SoundCard không; nếu có thì `arecord` sẽ báo bận.

### Đổi config (API URL, ...)

Config mặc định nằm trong bundle, đừng sửa trong `/opt`. Chép
`apps/linux/config/default.toml` ra một file riêng, sửa ở đó, rồi trỏ service tới
file đó bằng drop-in (UlmoOS cũng quy định sửa service của gói khác bằng drop-in):

```ini
# /etc/systemd/system/prana-station.service.d/ulmo.conf
[Service]
ExecStart=
ExecStart=/usr/bin/prana-station --config /etc/prana-elex/station.toml
```

Khi đó lệnh provision ở mục 3 cũng phải thêm `--config /etc/prana-elex/station.toml`.

## 5. Mạng và thời gian

- Chỉ cần HTTPS đi ra tới `backend.api_url` (qua 4G, Starlink hoặc Wi-Fi). Không
  mở port vào, không cần chung mạng LAN với điện thoại.
- Mỗi request đều ký kèm thời gian; lệch quá 300 giây thì API từ chối. CM4 không có
  RTC, nên trước khi đồng bộ NTP xong, Station sẽ bị từ chối với lỗi
  `DEVICE_REVOKED` (dễ hiểu nhầm là bị thu hồi). Giữ `systemd-timesyncd` của
  Raspberry Pi OS và cho nó ra được NTP.

## 6. Dữ liệu trên thẻ nhớ

| Đường dẫn | Nội dung |
| --- | --- |
| `/var/lib/prana-elex/.config/prana-elex/auth.json` | Danh tính Station (0600; dùng keyring nếu có) |
| `/var/lib/prana-elex/VHF_Storage/` | WAV + kết quả RX theo ngày, tự xoá sau 14 ngày |
| `/var/lib/prana-elex/label/` | Nhãn QR kích hoạt (giữ kín tới khi bàn giao) |

Không đưa `/var/lib/prana-elex` vào bản sao lưu hay image nhân bản.

## 7. Đầu ra cho Matrix OS

Module Matrix OS (tầng Connect, phía Ulmo viết) lấy kết quả VHF bằng cách đọc file
Station ghi ra. Station không mở socket hay API cục bộ.

### Vị trí và tên file

```text
/var/lib/prana-elex/VHF_Storage/RX/results/YYYY/MM/DD/YYYYMMDD_HHMMSS_<seq>.json
/var/lib/prana-elex/VHF_Storage/RX/audio/YYYY/MM/DD/YYYYMMDD_HHMMSS_<seq>.wav
```

Mỗi đoạn thoại có một file JSON (UTF-8), cùng tên với file WAV. Ngày trong tên file
và thư mục tính theo múi giờ chủ Station đặt trong app; chưa đặt thì theo giờ máy.

### Các field

| Field | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `audio_file` | string | Tên file WAV của đoạn (16 kHz, PCM16 mono) |
| `detected_language` | string | Mã ngôn ngữ nói, ví dụ `vi`, `en`; rỗng khi lỗi |
| `transcript_raw` | string | Chép lời thô |
| `transcript_restored` | string | Chép lời đã sửa chính tả, dấu câu |
| `translation` | string | Bản dịch sang `target_language` |
| `target_language` | string | `vi`, `en`, `zh`, `ja` hoặc `ko` |
| `confidence` | số 0 đến 1 | Độ tin cậy model tự chấm. `0` là không có điểm, không phải sai |
| `timestamp` | string | ISO-8601, luôn có múi giờ, ví dụ `2026-12-04T09:15:12.418302+00:00` |
| `error` | string hoặc `null` | `null` là thành công. Có giá trị (ví dụ `NETWORK_ERROR`) thì chỉ có audio, các field text rỗng |

Ví dụ thành công:

```json
{
  "audio_file": "20261204_161512_0007.wav",
  "detected_language": "vi",
  "transcript_raw": "tàu hải phòng một gọi đài cảng nghe rõ trả lời",
  "transcript_restored": "Tàu Hải Phòng 1 gọi đài cảng, nghe rõ trả lời.",
  "translation": "Hai Phong 1 calling port control, over.",
  "target_language": "en",
  "confidence": 0.87,
  "timestamp": "2026-12-04T09:15:12.418302+00:00",
  "error": null
}
```

Ví dụ mất mạng (chưa có text):

```json
{
  "audio_file": "20261204_161540_0008.wav",
  "detected_language": "",
  "transcript_raw": "",
  "transcript_restored": "",
  "translation": "",
  "target_language": "en",
  "confidence": 0.0,
  "timestamp": "2026-12-04T16:15:40.102315+07:00",
  "error": "NETWORK_ERROR"
}
```

### Khi đọc file

- Station ghi ra `<tên>.json.tmp` trước rồi mới đổi tên, nên module không bao giờ
  gặp file ghi dở. Bỏ qua các file `.tmp`.
- Một file có thể bị ghi đè một lần: khi gửi lại thành công một đoạn trước đó bị
  lỗi, Station ghi đè chính file đó (`error` thành `null`, có text). Module nên lấy
  tên file làm khóa và cập nhật bản ghi cũ, không tạo bản tin mới.
- File giữ 14 ngày (`retention_days`), sau đó WAV và JSON đều tự xoá.
- `/var/lib/prana-elex` có quyền `0750`, chủ là `prana-elex`. User chạy module (ví
  dụ `ulmo-device`) phải được thêm vào group `prana-elex` mới đọc được. Module chỉ
  đọc, không ghi hay xoá gì trong thư mục này.
- Nội dung hội thoại là dữ liệu nhạy cảm, chỉ hiển thị cho người được phép xem.

### Trạng thái cho dashboard (đề xuất)

| Trạng thái Ulmo | Khi nào |
| --- | --- |
| `good` | File mới nhất có `error` = `null` |
| `critical` | File mới nhất có `error` khác `null` |
| `stale` | Service `prana-station` không chạy (`systemctl is-active`) |

Lâu không có file mới thì không tính là `stale`, vì kênh VHF im lặng hàng giờ là
chuyện bình thường.

## 8. Kiểm tra trên board

```bash
systemctl status prana-station --no-pager
journalctl -u prana-station -f
arecord -l
```

Trong app, Station phải hiện online và đúng thiết bị thu. Lỗi hay gặp xem
[Troubleshooting](../troubleshooting.md); cài đặt và vận hành Station nói chung xem
[Getting Started](../getting-started.md#raspberry-pi-station).

## 9. Việc còn lại

- Stage `05-prana` chưa có trong `companion_os`; cần build image và test trên CM4.
- Dashboard ulmo-core chưa hiển thị trạng thái VHF/CommNav.
