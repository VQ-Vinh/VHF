# Tích hợp PRANA Station vào UlmoOS

Tài liệu này dành cho người dựng image **UlmoOS** (`gitlab.com/t5ship/companion_os`,
pi-gen Bookworm arm64 cho Companion Computer CM4). Nó mô tả PRANA Station ở mức
hệ điều hành (gói, service, file, phần cứng, mạng) và đề xuất cách đưa vào image.

> [!IMPORTANT]
> Các đoạn mã cho UlmoOS ở mục 2 và 3 là **đề xuất, chưa build thử** trong
> UlmoOS. Gói `.deb` và service đã chạy thật trên Raspberry Pi 4B với Raspberry
> Pi OS Bookworm/Trixie; CM4 cùng chip BCM2711 nhưng chưa được kiểm trên phần cứng
> Ulmo.

## 1. Station là gì trên hệ điều hành

PRANA Station là một tiến trình headless: thu audio VHF từ USB SoundCard, gửi
segment đã ký lên PRANA API, nhận job TX và điều khiển PTT. Nó không có UI trên
máy; người dùng điều khiển bằng app PRANA ELEX qua Cloud.

### Gói `.deb`

Gói `prana-elex_<version>_arm64.deb` được CI build trong container Raspberry Pi OS
Bookworm và đính kèm GitHub Release (kèm file `.sha256`). Nguồn đóng gói:
[`apps/linux/packaging/build.sh`](../../apps/linux/packaging/build.sh).

| Đường dẫn | Nội dung |
| --- | --- |
| `/opt/prana-elex/` | Bundle PyInstaller (Python + thư viện), có `config/default.toml` bên trong |
| `/usr/bin/prana-station` | Chạy Station (service gọi lệnh này) |
| `/usr/bin/prana-station-provision` | Tạo danh tính và in QR kích hoạt |
| `/lib/systemd/system/prana-station.service` | Unit systemd |

Phụ thuộc (`debian/control.in`): `libasound2`, `libportaudio2`, `libsndfile1`,
`liblgpio1`, `alsa-utils` (`arecord` là bắt buộc). Bundle link với glibc của
Bookworm nên chạy trên Bookworm trở lên, **chỉ arm64**.

`postinst` tạo user/group hệ thống `prana-elex`, thư mục `/var/lib/prana-elex`
(0750), tạo các nhóm `audio gpio dialout` nếu OS chưa có, thêm user vào các nhóm
đó, rồi `enable` và `restart` service (các lệnh `systemctl` đều `|| true`).
`postrm` chỉ `daemon-reload`; **không xoá** dữ liệu và danh tính.

### Unit systemd

Từ [`prana-station.service`](../../apps/linux/packaging/debian/prana-station.service):

| Thuộc tính | Giá trị |
| --- | --- |
| Chạy với | `User=prana-elex`, `Group=prana-elex`, `SupplementaryGroups=audio gpio dialout` |
| Thư mục làm việc | `WorkingDirectory=/var/lib/prana-elex` |
| Nơi giữ danh tính | `XDG_CONFIG_HOME=/var/lib/prana-elex/.config` |
| Khởi động | `After=network-online.target sound.target`, `WantedBy=multi-user.target` |
| Khi lỗi | `Restart=on-failure`, `RestartSec=5` |
| Hạn chế | `NoNewPrivileges=true`, `PrivateTmp=true` |

`WorkingDirectory` và `XDG_CONFIG_HOME` là một phần của hợp đồng: config đặt
`data_dir = "."` nên dữ liệu nằm theo thư mục làm việc, còn danh tính nằm theo
`XDG_CONFIG_HOME`. Mọi lệnh chạy tay (provision, debug) phải dùng **đúng** hai
giá trị này và đúng user `prana-elex`, nếu không nó sẽ tạo một Station khác.

## 2. Đưa vào image UlmoOS

UlmoOS build bằng pi-gen với stage riêng `build/stage-ulmo/` (`00-packages`,
`01-wfb-ng`, `02-rtl8812eu`, `03-ulmo`, `04-slim`). Cách ít đụng chạm nhất là
thêm một stage con **`05-prana`** cài gói `.deb` đã phát hành, chạy **sau**
`04-slim`. Vì vậy bước slim không gỡ được thư viện của gói, và không cần thêm gì
vào `PROTECTED`.

Đề xuất `build/stage-ulmo/05-prana/00-run.sh` (chạy trên máy build):

```bash
#!/bin/bash -e
# Fetch a pinned PRANA Station release and hand it to the chroot step.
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

Đề xuất `build/stage-ulmo/05-prana/01-run-chroot.sh` (chạy trong chroot arm64):

```bash
#!/bin/bash -e
. /tmp/prana.env
export DEBIAN_FRONTEND=noninteractive
apt-get install -y --no-install-recommends "${PRANA_DEB}"
rm -f "${PRANA_DEB}" /tmp/prana.env
systemctl enable prana-station.service
```

Ghi chú:

- Ghim phiên bản bằng `PRANA_VERSION` (có thể đặt trong `build/ulmo.env`). Không
  dùng "latest": image phải build lại ra đúng gói đã kiểm.
- Không chép file `.deb` vào `components/`; quy ước của UlmoOS chỉ để source ở đó.
- Trong chroot, `systemctl restart` của `postinst` thất bại nhưng đã được `|| true`;
  service sẽ chạy ở lần boot đầu.
- File script phải là LF, theo quy tắc của UlmoOS.

## 3. Provision từng board: không làm lúc build image

Mỗi Station có `station_id`, khóa Ed25519 và mã kích hoạt **riêng**. UlmoOS nạp
cùng một image cho nhiều CM4, nên tuyệt đối **không** chạy
`prana-station-provision` trong stage build và không nhân bản thẻ/eMMC đã
provision. Image chỉ chứa gói; danh tính được tạo trên từng board.

Khi board chưa provision, service vẫn chạy: nó tự tạo danh tính, in một mã ghép
tạm vào journal (làm mới khoảng 9 phút một lần) và không thu RX cho tới khi được
nhận trong app. Provision như dưới đây cho nhãn QR cố định, phù hợp bàn giao hơn.

Cách làm hiện tại (ADMIN, qua SSH, board đã có Internet), giống hệt
[`install.sh`](../../install.sh):

```bash
sudo install -d -o prana-elex -g prana-elex -m 0700 /var/lib/prana-elex/label
cd /var/lib/prana-elex && sudo -u prana-elex \
  env XDG_CONFIG_HOME=/var/lib/prana-elex/.config \
  /usr/bin/prana-station-provision --output /var/lib/prana-elex/label
sudo systemctl restart prana-station
```

Lệnh in QR ra terminal và lưu nhãn PNG/SVG vào `/var/lib/prana-elex/label/`.
Chủ Station đăng nhập app PRANA ELEX và quét QR đó. Chạy lại lệnh sẽ in lại đúng
mã cũ, không tạo Station mới.

Nếu muốn tự động (chưa kiểm thử): một unit oneshot chạy lệnh trên sau
`network-online.target`, với `ConditionPathExists=!/var/lib/prana-elex/label/`
và thử lại khi lỗi mạng. Không gộp vào `ulmo-provision`: unit đó chạy trước khi
chắc chắn có mạng, còn provision cần gọi PRANA API.

## 4. Phần cứng trên CM4

### Audio

- RX bắt buộc thu bằng ALSA qua `arecord -D hw:<card>,<device>`, không dùng
  PortAudio callback. Thiết bị được chọn từ app (**Cài đặt Station**).
- Gain đã kiểm cho USB SoundCard hiện dùng: **Mic Capture 18/28 (~+15 dB)**, lưu bằng
  `alsactl store`. Lúc build image không có card, nên phải đặt trên từng board:

  ```bash
  arecord -l                                   # tìm số card USB
  amixer -c <card> cset name='Mic Capture Volume' 18
  sudo alsactl store <card>
  ```

- UlmoOS tự đăng nhập phiên kiosk X11 của user `user`. **Cần kiểm tra** trên board
  thật rằng phiên đó không giữ USB SoundCard; nếu có, `arecord` sẽ báo bận.

### PTT (GPIO)

- Mặc định gói: PTT **bật**, BCM **GPIO17**, active-high (`[ptt]` trong
  [`apps/linux/config/default.toml`](../../apps/linux/config/default.toml)).
  Thứ tự TX: dừng RX, kích PTT, chờ 400 ms, phát, giữ 300 ms, nhả; watchdog 122 s.
- UlmoOS đã dùng GPIO4/5 (UART3), I²C và SPI; các chân đó không trùng GPIO17.
  Nhưng kế hoạch add-on của UlmoOS (`docs/04-KE-HOACH-MO-RONG.md` §3.2) có ví dụ
  `winch` với `backend = "gpio"`, `pin = 17`. **Hai bên không được dùng chung
  chân**: chốt với đội phần cứng trước khi đi dây.
- Nếu GPIO không khởi tạo được, Station vẫn chạy RX và heartbeat nhưng báo
  `ptt_ready=false` và không nhận job TX. Nó không bao giờ phát mà không có PTT.
- Kiểm tra thời gian PTT bằng LED hoặc tải giả trước khi nối mạch PTT của máy VHF.

### Đổi config (chân PTT, API URL…)

Config mặc định nằm trong bundle; đừng sửa trong `/opt`. Đặt một bản riêng
(chép từ `apps/linux/config/default.toml` rồi sửa) và trỏ service tới nó bằng
drop-in, đúng quy tắc "sửa service của gói khác bằng drop-in" của UlmoOS:

```ini
# /etc/systemd/system/prana-station.service.d/ulmo.conf
[Service]
ExecStart=
ExecStart=/usr/bin/prana-station --config /etc/prana-elex/station.toml
```

Lệnh provision ở mục 3 khi đó cũng phải thêm `--config /etc/prana-elex/station.toml`.

## 5. Mạng và thời gian

- Chỉ cần **HTTPS ra ngoài** tới `backend.api_url` (qua 4G, Starlink hoặc Wi-Fi).
  Không mở port vào, không cần cùng LAN với điện thoại.
- Mọi request được ký kèm thời gian và bị từ chối nếu lệch quá **300 giây**. CM4
  không có RTC, nên trước khi đồng bộ được NTP, Station sẽ bị API từ chối (lỗi
  hiện là `DEVICE_REVOKED`, dễ hiểu nhầm). Giữ `systemd-timesyncd` của Raspberry
  Pi OS và cho nó truy cập NTP.

## 6. Dữ liệu trên thẻ nhớ

| Đường dẫn | Nội dung |
| --- | --- |
| `/var/lib/prana-elex/.config/prana-elex/auth.json` | Danh tính Station (0600; dùng keyring nếu có) |
| `/var/lib/prana-elex/VHF_Storage/` | WAV + kết quả RX/TX theo ngày, tự xoá sau 14 ngày |
| `/var/lib/prana-elex/label/` | Nhãn QR kích hoạt (giữ kín tới khi bàn giao) |

Không đưa `/var/lib/prana-elex` vào bất kỳ bản sao lưu/nhân bản image nào.

## 7. Kiểm tra trên board

```bash
systemctl status prana-station --no-pager
journalctl -u prana-station -f
arecord -l
```

Trong app, Station phải hiện online, đúng thiết bị RX/TX, và `ptt_ready=true` nếu
dùng GPIO. Lỗi thường gặp: [Troubleshooting](../troubleshooting.md). Cài đặt và
vận hành Station nói chung: [Getting Started](../getting-started.md#raspberry-pi-station).

## 8. Việc còn mở

- Stage `05-prana` chưa có trong `companion_os`; cần build image và test trên CM4.
- Dashboard ulmo-core chưa hiển thị trạng thái VHF/PRANA.
- Chân PTT cho T5 USV cần chốt với kế hoạch add-on GPIO của UlmoOS.
- Hệ thống chưa có channel-busy sensing.
