# Đánh giá khả thi: tự thiết kế mạch line out cho VHF RX

Trạng thái: nghiên cứu trước khi vẽ mạch · 04/12/2026

## 1. Bối cảnh

Kế hoạch RnD VHF Component (04/12/2026 – 04/01/2027) đã có sẵn các việc cần mạch tự làm:

| Việc | Thời gian | Liên quan |
| --- | --- | --- |
| Sắp xếp dây và vẽ lại mạch | 04–08/12 (5 ngày) | Mạch line out trong tài liệu này |
| Vẽ case bao ngoài | 08–10/12 (3 ngày) | Cần biết trước kích thước PCB và vị trí đầu nối |
| Trả dữ liệu ra ngoài dây USB 2.0 | 11–14/12 (4 ngày) | Ảnh hưởng tới lựa chọn phương án C bên dưới |
| Viết DOCUMENT | 04/12 – 04/01 | Báo cáo ULMO, Hình 2.2 và Bảng 2.5–2.6 |

Hiện trạng (xem [`docs/diagrams/vhf-rx-hardware-wiring`](../diagrams/README.md)): Uniden UM380,
dây đỏ và xanh dương của cáp ACC (loa ngoài) → K-28 → RCA → jack Mic in (vàng) của USB Sound
Card 5HV2 → Raspberry Pi.

## 2. Vấn đề của chuỗi hiện tại

1. **Lệch mức tín hiệu.** K-28 hạ mức loa xuống mức line (cỡ vài trăm mV tới ~1 V) để cắm
   vào amply, nhưng ngõ vào lại là jack **Mic** của 5HV2, vốn dành cho tín hiệu nhỏ hơn
   nhiều và có mạch tăng âm (mic booster). Mức tín hiệu phải bù bằng ba núm (VOLUME của
   UM380, gain của K-28, `Mic Capture`), dễ bị clipping và khó lặp lại giữa các bộ.
2. **Ngõ Mic có điện áp phân cực.** Họ chip USB audio phổ biến (C-Media CM108) cấp nguồn
   phân cực khoảng 4,5 V cho micro electret ngay trên jack [1]. Phía cắm vào cần tụ chặn DC.
3. **Không cách ly mát.** Mát của máy VHF (nguồn 13,8 V của tàu) nối thẳng vào mát USB của
   Pi qua K-28. Trên tàu dễ gây ù hoặc rít theo máy phát. Ngoài ra, nếu dây xanh dương
   không thật sự là mát (ngõ loa kiểu BTL) thì nối nó vào mát Pi có thể làm hỏng tầng
   công suất loa. Sách UM380 ghi dây xanh là "External Speaker (−, GND)" [2], nhưng cần đo
   để chắc.
4. **Lắp đặt.** Dây dẹt, mối nối quấn băng keo, hai khối rời (K-28 và 5HV2) không hợp
   với case kín đặt trên tàu.

## 3. Các phương án

**A. Giữ nguyên K-28 + 5HV2.** Không làm gì thêm, chỉ gom vào case.

**B. PCB thụ động: biến áp cách ly + chia áp + chặn DC (đề xuất).** Một board nhỏ thay
K-28, ra jack 3,5 mm cắm vào 5HV2:

```
ACC đỏ ──R──┐                  ┌── R chia áp (trimmer) ──┬── C chặn DC ── Tip  → Mic in 5HV2
            │  biến áp 1:1     │                         │
ACC xanh ───┘  600 Ω, cách ly  └─────────────────────────┴── R xuống mát ── Sleeve
```

Đây là kiểu mạch giao tiếp radio – sound card đã được dùng rộng rãi trong giới vô tuyến
nghiệp dư: biến áp 600:600 Ω để cách ly, cộng mạch chia áp khi vào jack Mic nhạy [3][4][5].
Một biến áp line 600 Ω:600 Ω kiểu SMD như Bourns SM-LP-5001 có đáp tuyến ±0,25 dB trong
200 Hz – 4 kHz và suy hao chèn tối đa 2 dB [6], phủ hết dải tiếng VHF (300–3000 Hz).

**C. PCB tích hợp USB audio.** Một board gồm phần cách ly của B cộng chip USB audio (ví dụ
họ CM108: tích hợp ADC, mic booster, PLL, regulator, USB transceiver [1]), ra thẳng cáp USB
2.0 tới Pi, bỏ hẳn dongle 5HV2. Linux nhận ngay bằng `snd-usb-audio`, Station không cần sửa.

**D. ADC I2S gắn thẳng vào Pi (header 40 chân).** Bỏ cả USB. Phải viết device tree overlay và
chạy lại toàn bộ kiểm chứng RX trên ALSA.

### So sánh

| Tiêu chí | A. K-28 | B. Thụ động | C. USB audio tích hợp | D. I2S |
| --- | --- | --- | --- | --- |
| Độ khó thiết kế | Không | Thấp | Trung bình (USB, QFN/LQFP, thạch anh) | Trung bình–cao |
| Cách ly mát | Không | Có | Có | Tuỳ thiết kế |
| Khớp mức vào Mic | Kém | Tốt (tính theo đo đạc) | Tốt | Tốt |
| Sửa phần mềm | Không | Không | Không | Có (overlay, ALSA) |
| Số khối trong case | 2 | 2 (board + 5HV2) | 1 | 1 (gắn Pi) |
| Rủi ro bản đầu | — | Thấp | Trung bình | Cao |
| Khớp kế hoạch 04–08/12 | — | Tốt | Khó kịp | Không kịp |

## 4. Đánh giá khả thi phương án B

**Khả thi cao.** Mạch thụ động có vài linh kiện, PCB 2 lớp, không cần firmware, phần mềm
Station giữ nguyên. Ước lượng chạy được ngay ở bản PCB đầu khoảng 80–90%; phần còn lại
thường chỉ là đổi giá trị điện trở chia áp hoặc thêm lọc nhiễu, có trimmer nên ít khi phải
đặt lại board.

Rủi ro và cách giảm:

| Rủi ro | Cách giảm |
| --- | --- |
| Tính sai hệ số chia áp (tiếng nhỏ hoặc clipping) | Đo mức thật trước (mục 7); dùng trimmer |
| Ngõ loa UM380 là BTL | Biến áp cách ly: hai dây vào cuộn sơ cấp, không dây nào nối mát Pi |
| Nhiễu từ nguồn 5 V của Pi hoặc từ chính 5HV2 | Biến áp không xử lý được; nếu gặp thì lọc nguồn hoặc chuyển sang C |
| Biến áp rẻ làm méo hoặc mất âm trầm | Chọn biến áp line 600:600 có datasheet; dải VHF hẹp nên ít ảnh hưởng |
| Mức tối đa ngõ Mic của 5HV2 chưa rõ (listing không ghi chip [7]) | Đo clipping bằng `arecord`; xem tên chip bằng `lsusb` / `cat /proc/asound/cards` |

## 5. Mức phù hợp với kế hoạch

- **04–08/12, vẽ lại mạch:** đủ cho phương án B: đo đạc, ráp thử breadboard, vẽ schematic và
  PCB, đặt hàng. Thời gian sản xuất và vận chuyển PCB nằm ngoài khung 5 ngày, nên board thật
  về sau mốc này. Trong lúc chờ dùng bản breadboard.
- **08–10/12, vẽ case:** cần chốt **kích thước board, lỗ bắt vít và vị trí đầu nối** ngay
  khi xong layout, trước ngày 08/12, để case không phải vẽ lại.
- **11–14/12, trả dữ liệu qua USB 2.0:** nếu việc này có ý định gom thành một đầu USB duy
  nhất ra khỏi case, phương án C hợp hơn. Đề xuất làm B trước cho kịp mốc, giữ C làm bản
  sau khi đã có số liệu đo từ B.

## 6. Kiến trúc case: Raspberry Pi + PCB giao tiếp

Case chứa Raspberry Pi 4 và PCB, nhận trực tiếp các dây ra của máy VHF. Như vậy PCB
là **board giao tiếp** giữa thế giới bên ngoài và Pi, không chỉ là mạch line out:

```
        thành case                         bên trong case
 ACC đỏ / xanh ──► [đầu nối có khoá] ──► PCB: biến áp cách ly → chia áp → chặn DC ─► SoundCard ─USB─► Pi
 Nguồn 5 V USB-C ─► [lỗ USB-C ở thành case] ─────────────────────────────────────────────────────► Pi
 Mạng / USB 2.0 ◄────────────────────────────────────────────────────────────────────────────────── Pi
```

Hệ quả cho thiết kế:

- **Đầu nối ở thành case thay cho mối nối băng keo.** Hai dây ACC vào bằng đầu nối có khoá
  (ví dụ terminal block cắm rời hoặc đầu nối tròn kiểu GX12), lỗ dây có cable gland. Năm
  dây ACC không dùng vẫn bọc cách điện bên ngoài case, không đưa vào.
- **PCB chồng lên Pi 4 qua lỗ ốc (đã chốt).** PCB theo khổ HAT 65 × 56,5 mm, bốn lỗ M2,5
  trùng bốn lỗ của Pi 4 (cách nhau 58 × 49 mm, tâm lỗ cách mép 3,5 mm), bắt bằng cọc đồng
  M2,5. Khổ này nằm gọn phía header, không chồng lên cụm cổng USB/Ethernet cao ở đầu kia
  của Pi. Case chỉ cần một cụm bốn lỗ vít cho cả Pi và PCB. Phương án B là mạch thụ động,
  không cần lấy gì từ header 40 chân; nên vẫn chừa vị trí header trên PCB cho bản sau
  (E3, hoặc lấy 5 V cho module USB audio). Chiều cao cọc: khoảng 11–12 mm nếu sau này
  cắm header chồng; nếu không dùng header thì chọn theo linh kiện cao nhất dưới PCB (biến
  áp) và độ thông thoáng cho tản nhiệt CPU.
- **SoundCard trong case.** Dongle 5HV2 có dây và cục lọc ferrite, chiếm chỗ nên không
  giữ trong case; các phương án thay thế ở mục 6.2.
- **Nguồn: USB-C riêng (đã chốt 04/12/2026).** Pi lấy 5 V (khoảng 3 A) qua cổng USB-C,
  case có một lỗ cho cáp này; PCB không có mạch nguồn. Không lấy 12 V của tàu, nên Pi không
  chung nguồn với máy VHF. Biến áp cách ly vẫn giữ: nếu adapter USB-C cắm vào điện tàu, mát
  của nó vẫn có thể gặp mát máy VHF qua đường âm thanh.
- **Phương án C hợp hơn khi đã gom vào một case.** Một board có cả phần cách ly và chip USB
  audio sẽ bỏ được dongle, chỉ còn một cáp USB ngắn tới Pi. Đổi lại là thiết kế USB và chip
  khó hơn, khó kịp mốc 04–08/12, nên vẫn đề xuất B cho bản đầu và C cho bản sau.

Đã chốt (04/12/2026): **Raspberry Pi 4**, nguồn USB-C riêng, PCB chồng lên Pi qua lỗ ốc,
không giữ dongle 5HV2 trong case. Còn phải chốt: loại đầu nối (mục 6.1) và cách thay dongle
(mục 6.2).

Bản vẽ PCB phương án B (KiCad, linh kiện 0805, chưa đặt board):
[`hardware/vhf-rx-interface`](../../hardware/vhf-rx-interface/README.md).

Chọn Pi 4 thay cho CM4: Station đã chạy thật trên Pi 4B, không cần carrier, có header 40 chân
và lỗ ốc chuẩn HAT. Đổi lại phải xử lý hai điểm: lưu trữ trên thẻ microSD (dùng thẻ loại High
Endurance hoặc boot từ SSD qua USB, vì Station ghi WAV/JSON liên tục) và việc UlmoOS hiện
dựng cho CM4 (cần xác nhận với người phụ trách UlmoOS rằng image chạy trên Pi 4; cùng chip
BCM2711). Ba mặt cổng của Pi 4 là cố định, case phải theo bố cục đó: USB-C và micro-HDMI một
cạnh, USB/Ethernet một cạnh, khe thẻ microSD cạnh đối diện.

### 6.1. Đầu nối cho hai dây ACC ở thành case

Đầu cáp ACC của UM380 là dây trần, nên phía máy VHF luôn có một mối nối (hàn + ống co nhiệt có
keo). Đầu nối chỉ quyết định phía case:

| Loại | Chống nước | Tháo lắp | Ghi chú |
| --- | --- | --- | --- |
| Cable gland (PG7) + terminal vít trên PCB | Tốt (gland IP68) | Phải mở case | Rẻ, đơn giản nhất; hợp cho bản thử |
| Terminal block cắm rời 2 chân (3,81 / 5,08 mm) | Không, cần gland | Rút ra được | Đi dây tại chỗ không cần hàn |
| GX12 / GX16 (đầu nối "aviation") | Kém, bản thường không kín nước | Vặn ren | Rẻ, phổ biến; không nên dùng trên boong |
| M12 A-code 4 chân gắn panel | IP67–IP68 khi cắm [8][9] | Vặn ren, có cáp đúc sẵn | Chuẩn công nghiệp; đắt hơn |
| Jack 3,5 mm | Không | Dễ lỏng | Không dùng |

Đề xuất: bản thử dùng cable gland + terminal trên PCB; bản lắp trên tàu dùng **M12 A-code 4 chân**
(2 chân tín hiệu, 2 chân dự phòng), mua cáp đúc sẵn một đầu M12 rồi nối với dây ACC. IP67/68
chưa phải chứng nhận hàng hải (muối, rung), nên case vẫn nên đặt trong khoang khô.

### 6.2. Thay dongle 5HV2

| Phương án | Cách làm | Ưu | Nhược |
| --- | --- | --- | --- |
| **E1. Module USB audio dạng board** | Board CM108 không vỏ gắn trên PCB giao tiếp, nối cổng USB-A của Pi 4 bằng cáp USB ngắn (gập góc) | Đổi ít nhất; Station không sửa; vẫn USB Audio Class | Vẫn là một board rời trong case |
| **E2. Chip USB audio trên PCB (phương án C)** | CM108B (không cần thạch anh [10]) hoặc CM119 trên chính PCB giao tiếp, nối USB-A của Pi 4 | Một board duy nhất; có thiết kế tham khảo cho giao tiếp radio [11][12] | Thiết kế USB và hàn chip SMD; khó kịp 08/12 |
| **E3. Codec I2S trên header 40 chân** | Ví dụ Raspberry Pi Codec Zero (DA7212, có AUX in mức line [13]) hoặc tự làm ADC I2S | Cắm thẳng lên header Pi 4, không qua USB | Chiếm header 40 chân; cần overlay; phải kiểm chứng lại toàn bộ RX vì không còn là thiết bị USB |

Đề xuất: **E1 cho bản đầu** (đổi ít nhất, vẫn kịp mốc), **E2 cho bản sau** khi đã có số đo mức
tín hiệu thật. Với E1/E2, mức ra của PCB giao tiếp vẫn tính cho ngõ Mic của chip USB audio; với
E3 thì tính cho ngõ AUX mức line.

**Cập nhật 07/12:** đã chọn **E2** cho board v0.2 (`hardware/vhf-rx-interface/`). CM108B nằm
trên PCB giao tiếp; board nối Pi 4 bằng một cáp USB-C sang USB-A, bỏ jack 3,5 mm và dongle.
Ngõ MICIN của CM108B tự phân cực về VREF 1,75 V qua 10 kΩ, không có phân cực 4,5 V như ngõ
Mic của dongle, nên mục 7.3 đổi thành: đo mức ghi qua CM108B trên board và chốt lại mức Mic
Capture trên Pi. Mô phỏng cho E2 ở `hardware/vhf-rx-interface/sim/RESULTS.md`.

## 7. Việc cần làm trước khi vẽ

1. **Dây xanh dương có phải mát:** đo thông mạch tới dây đen của cáp nguồn và điện áp DC
   giữa hai dây (phải bằng 0). Làm khi máy đang bật.
2. **Mức tín hiệu ra:** đo điện áp AC giữa dây đỏ và dây xanh ở mức VOLUME định dùng, khi
   có người nói trên kênh (đồng hồ AC hoặc oscilloscope).
3. **Ngõ Mic của 5HV2:** xác định chip, đo điện áp phân cực trên Tip khi cắm USB, và tìm
   mức vào bắt đầu clipping bằng `arecord` với tín hiệu tăng dần.
4. **Ráp thử breadboard** phương án B với biến áp và điện trở thật, thu bằng Station, so
   với bản K-28 hiện tại.

Có số liệu ba mục đầu thì chốt được giá trị linh kiện; mục 4 xác nhận trước khi đặt PCB.

## 8. Đề xuất

Làm **phương án B** cho mốc 04–08/12. Đây là thay đổi nhỏ nhất giải quyết được cả bốn vấn
đề ở mục 2, không đụng phần mềm, và cho kích thước board sớm để vẽ case. Phương án C để
dành cho bản sau nếu cần một board duy nhất ra USB 2.0.

## Tài liệu tham khảo

1. C-Media, *CM108 Datasheet v1.6* (MIC bias khoảng 4,5 V; tích hợp ADC, mic booster, USB),
   bản lưu tại [mikrocontroller.net](https://mikrocontroller.net/attachment/192639/CM108_DataSheet_v1.6.pdf).
2. Uniden, *UM380 Owner's Manual*, mục Connecting accessories (`references/VHF_UM380om.pdf`).
3. [Kenwood TS-430s Interface to a PC Sound Card](https://solorb.com/elect/hamcirc/ts430interface) — biến áp cách ly 600:600 Ω.
4. [SC2 sound card interface](https://personal.colby.edu/~trberger/pages/pdfs/FoxDeltasc2-doc.pdf) — hai biến áp 600:600 Ω cho micro và loa.
5. [TAPR, N5EG interface note](https://web.tapr.org/~n5eg/index_files/Page360.htm) — chia áp khi vào jack Mic.
6. Bourns, *SM-LP-5001 datasheet*, bản tại [Mouser](https://www.mouser.com/datasheet/2/54/SMLP5001-778036.pdf).
7. [Newegg, 5HV2 USB 7.1 sound card listing](https://www.newegg.com/p/23H-00MY-00038) — không ghi tên chip.
8. [Stewart Connector M12 A-code](https://www.digikey.ca/en/product-highlight/s/stewart-connector/harsh-environment-m12-circular-connectors-ss-12000-series) — IP67 khi lắp.
9. [Amphenol LTW M12A-04PMMR](https://www.digikey.ca/en/products/detail/amphenol-ltw/M12A-04PMMR-SF8002/21300353) — 4 chân gắn panel.
10. C-Media, *CM108B datasheet*, bản tại [LCSC](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/1902141615_Cmedia-CM108B_C371347.pdf).
11. [k0swe/cm108b-eval](https://github.com/k0swe/cm108b-eval) — board đánh giá CM108B.
12. ZL1BQE, [USB Radio Interfaces](https://www.i2cchip.com/radio/zl1bqe/USB_Radio_Interfaces.pdf) — giao tiếp radio dùng CM119.
13. [Raspberry Pi Codec Zero](https://www.raspberrypi.com/products/codec-zero/).
