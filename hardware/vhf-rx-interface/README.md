# PCB giao tiếp VHF RX (v0.2, phương án E2, bản nháp)

Board thay bộ K-28 và cả USB SoundCard. Board nhận hai dây loa ngoài (ACC đỏ/xanh) của
Uniden UM380, cách ly mát bằng biến áp 600:600 Ω, hạ mức tín hiệu, rồi đưa vào chip USB
audio CM108B ngay trên board. Board nối với Raspberry Pi 4 bằng **một sợi cáp USB 2.0**
(cổng USB-C trên board sang cổng USB-A của Pi); không còn jack 3,5 mm hay dongle SoundCard.
Board bắt chồng lên Pi 4 qua bốn lỗ ốc theo khổ HAT. Lý do chọn phương án xem ở
[đánh giá khả thi](../../docs/hardware/line-out-pcb-feasibility.md).

**Trạng thái:** schematic qua ERC (0 lỗi), PCB qua DRC (0 lỗi, 0 chưa nối, khớp schematic,
gồm luật cách ly 3 mm). Đã mô phỏng bằng Ansys Nexxim ([kết quả](sim/RESULTS.md)).
**Chưa đặt board.** Giá trị chia áp là tạm, chỉ chốt sau khi đo xong mục 7 của tài liệu khả
thi và thử trên phần cứng thật.

```
ACC đỏ ─J1.2─ R1 ─┬─ T1.3 ┐            ┌ T1.6 ─┬─ R3 ─ RV1 (chia áp) ─ C2 ─┬─ MICIN  ┐
                  C1      │ 600:600 Ω  │      R2                         C3, J3   │ U1 CM108B ─ R7/R8 ─ U2 (ESD) ─ J2 USB-C → Pi
ACC xanh ─J1.1────┴─ T1.1 ┘  cách ly   └ T1.4 ─┴──────────── GND ─────────┴────────┘   (nguồn 5 V lấy từ VBUS qua FB1)
```

Pi thấy board như một USB SoundCard họ CM108 bình thường (driver `snd-usb-audio` có sẵn), nên
phần mềm Station không phải sửa. Chỉ có mức thu chuẩn trên Pi phải đo lại: mức Mic Capture
18/28 trong `AGENTS.md` và `install.sh` là của dongle cũ, và cần kiểm tra lại tên control
ALSA ("Mic Capture Volume") với chip trên board.

## Linh kiện

Linh kiện dán dùng cỡ **0805**, trừ U1 (LQFP-48, chân 0,5 mm) và U2 (SOT-23-6). BOM đầy đủ ở
`output/vhf-rx-interface-bom.csv`.

| Ref | Giá trị (tạm) | Gói | Ghi chú |
| --- | --- | --- | --- |
| J1 | Terminal vít 2 chân 5,08 mm | Phoenix MKDS 1,5/2 | ACC+ (đỏ) chân 2, ACC− (xanh) chân 1 |
| R1 | 100 Ω | 0805 | Hạn dòng sơ cấp |
| C1, C3 | 1 nF C0G 50 V | 0805 | Lọc RF (máy phát VHF ở gần) |
| T1 | Bourns SM-LP-5001 | SMD 6 chân | 600:600 Ω, cách ly 2000 V<sub>RMS</sub>; footprint tự vẽ theo datasheet |
| R2 | 620 Ω | 0805 | Tải thứ cấp |
| R3 + RV1 | 22 kΩ + trimmer 1 kΩ (Bourns 3314J) | 0805 / SMD | Chia áp, tối đa khoảng 1/23 |
| C2 | 1 µF X7R 16 V | 0805 | Chặn DC 1,75 V (VREF) của MICIN |
| U1 | CM108B (LCSC C371347) | LQFP-48 | USB audio codec, không cần thạch anh; chế độ headset, cấp nguồn từ bus (100 mA) |
| C12, C11, C9, C10 | 4,7 µF / 4,7 µF / 4,7 µF / 1 µF | 0805 | VREF, AREG36, DREG33, DREG18 của U1 |
| C4, C5–C7 | 10 µF, 3 × 100 nF | 0805 | Lọc +5 V cho U1 |
| FB1 | Ferrite 600 Ω @ 100 MHz | 0805 | VBUS → +5 V |
| U2 | USBLC6-2SC6 | SOT-23-6 | Chống ESD cho D+/D− và VBUS |
| R7, R8 | 22 Ω | 0805 | Điện trở nối tiếp D−/D+ |
| R5, R6 | 5,1 kΩ | 0805 | Kéo CC1/CC2 xuống GND (thiết bị USB-C) |
| D1, R9 | LED xanh + 1 kΩ | 0805 | Sáng khi Pi đã nhận thiết bị USB (chân LEDO) |
| J2 | USB-C 16 chân (HRO TYPE-C-31-M-12) | SMD + chân giữ | Chỉ dùng USB 2.0 |
| J3 | 2 pad 2,54 mm | THT | Điểm đo MICIN (chân 1) và GND (chân 2); không hàn |
| J4 | Socket 2×20 | THT, mặt dưới | **Không hàn**; chỉ giữ chỗ cho bản sau |

Khi đổi mức tín hiệu chỉ cần đổi R1, R3 hoặc RV1, không phải đi dây lại. Hai cuộn của T1
đối xứng nên chiều nối sơ cấp chỉ đảo pha âm thanh, không ảnh hưởng.

## Kích thước cho người vẽ case

Toạ độ tính từ góc trên bên trái của board, nhìn từ mặt linh kiện, header 40 chân ở cạnh trên:

- Board 65 × 56,5 mm, dày 1,6 mm, 2 lớp, bo góc R3.
- Bốn lỗ M2,5 (khoan 2,7 mm, không mạ) ở (3,5; 3,5), (61,5; 3,5), (3,5; 52,5) và
  (61,5; 52,5). Trùng lỗ Pi 4 (58 × 49 mm). Dùng cọc đồng ~11 mm.
- J1 (dây ACC vào) ở cạnh trái, phía khe thẻ microSD của Pi; miệng luồn dây quay ra mép trái
  (cách mép khoảng 1,2 mm), vít siết ở mặt trên. Chân 1 (vuông, phía trên) = ACC− xanh,
  chân 2 = ACC+ đỏ.
- J2 (cổng USB-C) ở cạnh dưới (phía cổng HDMI/USB-C của Pi), miệng cổng sát mép board, tâm
  miệng cách cạnh trái board 53 mm, tâm lỗ cắm cao khoảng 3,2 mm so với mặt dưới board. Khe
  khoét trên case cho đầu cáp USB-C cần khoảng 13 × 7 mm. Cáp USB-C sang USB-A vòng về một
  cổng USB 2.0 (màu đen) của Pi.
- LED D1 ở góc phải trên vùng linh kiện; nếu muốn nhìn được từ ngoài case thì chừa lỗ nhỏ
  hoặc ống dẫn sáng tại đó.
- Mọi linh kiện ở mặt trên; mặt dưới (phía Pi) chỉ có chân THT. J4 không hàn.
- Mô hình 3D để đặt vào case: `output/vhf-rx-interface.step` (ảnh: `output/vhf-rx-interface-3d.png`).
  T1 không có model của hãng, GrabCAD hay MakerWorld, nên được dựng theo bản vẽ datasheet
  bằng `tools/make_t1_step.py` (FreeCAD) thành `3d/SM-LP-5001.step`. Thân đúng kích thước
  ngoài, chân đơn giản hoá.
- Ghép với Raspberry Pi 4 và 4 cọc đồng M2,5 × 11 mm: `tools/make_assembly.py` (FreeCAD) ra
  `output/vhf-rx-interface-pi4-assembly.step` và ảnh `.png` cùng tên. Model Pi 4 lấy từ
  [GrabCAD](https://grabcad.com/library/raspberry-pi-4-model-b-1) (Hasanain Shuja), tải về
  `3d/vendor/RPi4-ModelB-HasanainShuja.step`; điều khoản không cho phân phối lại nên thư mục đó
  và hai file ghép đều bị gitignore. Script kiểm tra 4 lỗ trùng lỗ Pi và chân 1 header Pi nằm
  đúng dưới chân 1 của J4, và báo đầu cáp USB-C (khối 12,4 × 6,5 × 25 mm) cắm vào J2 có chạm
  phần nào của Pi không (hiện tại: không chạm).
- Thư viện KiCad 10 không có model của cổng USB-C HRO, nên `tools/make_usbc_step.py` (FreeCAD)
  dựng một khối vỏ theo kích thước ngoài trong bản vẽ của hãng thành
  `3d/USB-C-HRO-TYPE-C-31-M-12.step`.
- Với cọc 11 mm, đầu chân header 40 chân của Pi còn cách mặt dưới board 2,7 mm. J4 không hàn
  nên không sao; nếu sau này dùng J4 thì phải đổi sang header nối dài.

## Luật đi dây

- Track sơ cấp (netclass `Primary`: ACC_P, ACC_N, PRI_P) rộng 0,5 mm. VBUS, +5 V và tín hiệu
  thứ cấp 0,4 mm; MICIN 0,3 mm; D+/D− và các chân 0,5 mm của U1 0,25 mm.
- Bản v0.1 chưa khai báo netclass `Primary` trong `.kicad_pro`, nên luật cách ly 3 mm thực ra
  chưa chạy. Đã thêm ở v0.2. Pad không nối (chân 2 của T1) không tính là đích cách ly.
- Cáp USB chỉ có một cặp D+/D− nhưng cổng USB-C có hai hàng chân: D+ của hai hàng nối dưới
  thân cổng, D− nối vòng phía trên. Thứ tự chân của CM108B ngược với thứ tự sau U2 nên USBDM
  đi xuống lớp dưới một đoạn ngắn qua hai via. Chân VBUS của U2 nằm giữa hai đường dữ liệu nên
  VBUS cũng đi lớp dưới. Ngoài hai chỗ này, lớp dưới là mặt GND liền.
- Mọi đoạn theo bội số 45°; chỗ đổi hướng vát bằng góc 135°, không có góc 90° giữa đường.
  Track rẽ nhánh ngay tại pad, không tạo chữ T giữa đường.
- `vhf-rx-interface.kicad_dru` bắt DRC báo lỗi nếu đồng sơ cấp cách đồng thứ cấp, GND hay
  lỗ khoan dưới 3 mm.
- Kiểm tra góc: `python tools/check_track_angles.py` (báo lỗi đoạn lệch 45° hoặc góc ≤ 90°
  không nằm trên pad).

## Cách ly

Vùng sơ cấp (J1, R1, C1, chân 1–3 của T1) không có mặt mát ở cả hai lớp. Mặt GND hai lớp
chỉ đổ từ x = 26 mm trở sang phải, nên đồng sơ cấp cách đồng thứ cấp khoảng 6,5 mm qua
thân T1. Lỗ ốc phía trái (nối mát Pi qua cọc đồng) cách đồng sơ cấp trên 14 mm.

## Tệp

| Tệp | Nội dung |
| --- | --- |
| `vhf-rx-interface.kicad_pro/.kicad_sch/.kicad_pcb` | Project KiCad 10 |
| `vhf-rx-interface.kicad_sym`, `vhf-rx-interface.pretty/` | Symbol T1, CM108B; footprint T1 và USB-C (J2) vẽ theo datasheet |
| `output/` | PDF schematic, BOM CSV, ảnh layout, STEP, ảnh 3D, bản in 1:1 để đặt thử linh kiện |
| `3d/` | Model T1 và cổng USB-C tự dựng; `3d/vendor/` (gitignore) chứa model bên thứ ba như Pi 4 |
| `sim/` | Netlist Nexxim, script chạy mô phỏng, đồ thị và `RESULTS.md` |
| `tools/` | Kiểm tra góc track, dựng model T1 và USB-C, ghép board với Pi 4 |

Kiểm tra lại bằng `kicad-cli`:

```powershell
$k = "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\kicad-cli.exe"
& $k sch erc hardware\vhf-rx-interface\vhf-rx-interface.kicad_sch
& $k pcb drc --refill-zones hardware\vhf-rx-interface\vhf-rx-interface.kicad_pcb
```

## Mô phỏng

ADS 2020 trên máy không chạy được simulator từ dòng lệnh (license thiếu tính năng
"Linear Simulator"), nên mô phỏng chạy bằng Nexxim trong Ansys Electronics Desktop Student,
chế độ batch:

```powershell
python hardware/vhf-rx-interface/sim/run_sim.py
```

Script nạp `sim/vhf_rx_interface.sp` vào một Circuit design làm netlist data block, chạy
DC, AC (vi sai theo vị trí trimmer và common mode) và quá độ (mức ra theo mức vào, CM108B
khởi động) dưới dạng setup của AEDT. Ngõ MICIN mô hình theo datasheet CM108B: 10 kΩ về VREF
1,75 V.
AEDT tự vẽ đồ thị và xuất ảnh ra `sim/plots/*.jpg` (`sim/aedt_run.py`); Python chỉ đọc số
liệu từ kết quả từng setup để ghi `sim/RESULTS.md`. Project AEDT nằm ở `sim/build/vhf_rx.aedt`
(gitignore), mở bằng giao diện AEDT để xem hay chỉnh đồ thị. Mô hình T1 lấy từ datasheet; các giá trị giả định ghi rõ trong
`RESULTS.md`. Mô phỏng không thay được việc đo mức thật trên UM380.

## Đối chiếu footprint với datasheet

Mỗi footprint so với land pattern khuyến nghị của hãng cho đúng mã linh kiện:

| Ref | Linh kiện | Footprint | Kết quả |
| --- | --- | --- | --- |
| J2 | HRO TYPE-C-31-M-12 | `vhf-rx-interface:USB_C_HRO_TYPE-C-31-M-12` | Footprint thư viện KiCad lệch datasheet: pad dài 1,45 mm và lùi vào trong khoảng 0,37 mm, lỗ định vị Ø0,65, rãnh chân vỏ phía trước khoan 0,6 × 1,2 (datasheet 0,6 × 1,4: chân có thể không lọt). Đã vẽ footprint riêng theo datasheet: pad dài 1,14 mm, lỗ Ø0,60, rãnh trước 0,6 × 1,4 / đồng 0,9 × 1,7, rãnh sau 0,6 × 1,7 / đồng 0,9 × 2,0 |
| U1 | CM108B, LQFP-48 7 × 7 | `Package_QFP:LQFP-48_7x7mm_P0.5mm` | Khớp: bước 0,5, chân 0,2 mm; đầu chân tới đầu chân 8,9–9,1, pad phủ 6,85–9,8 mm |
| U2 | USBLC6-2SC6, SOT23-6L | `Package_TO_SOT_SMD:SOT-23-6` | Khớp: ST khuyến nghị pad 0,60 × 1,20, hai hàng cách 2,30; KiCad 0,60 × 1,325, cách 2,275 |
| T1 | Bourns SM-LP-5001 | `vhf-rx-interface:Bourns_SM-LP-5001` | Khớp: pad 3,0 × 1,5, bước 2,54, mép ngoài hai hàng 15,0 mm; thứ tự chân 1–3 / 6–4 |
| RV1 | Bourns 3314J-1-102E | `Potentiometer_SMD:Potentiometer_Bourns_3314J_Vertical` | Kích thước khớp (pad 1,3 × 2,0 cách 2,3; pad giữa 2,0 × 2,0; hai hàng cách 4,0). Chân 1 và 3 có thể ngược so với hình nhìn trên của Bourns: chỉ đổi chiều vặn tăng/giảm, không ảnh hưởng hàn |
| J1 | Phoenix MKDS 1,5/2-5,08 | thư viện KiCad | Chưa đối chiếu được datasheet (trang Phoenix lỗi 503): lỗ 1,3 mm, bước 5,08. Cần thử với linh kiện thật |
| R, C, FB1, D1 | 0805 | thư viện KiCad (IPC-7351) | Chưa có MPN. Khi chọn mã LED phải kiểm tra vạch cực âm: footprint lấy chân 1 là K |

Footprint J2 mới làm pad GND cách lỗ định vị 0,233 mm, đúng hình học của HRO, nên
`.kicad_dru` có luật nới hole clearance xuống 0,2 mm cho riêng J2.

DRC còn hai cảnh báo đã biết: vạch silkscreen của footprint J2 sát mép board. Đó là vạch
đánh dấu mép của chính cổng USB-C, nằm ở mép là đúng vị trí. Pad GND của J2 nối đặc (không
dùng thermal) vào mặt GND vì nằm kẹp giữa pad VBUS và chân vỏ.

## Trước khi đặt board

1. Đo theo mục 7 của tài liệu khả thi, rồi chốt R1/R3/RV1. Đo lại mức Mic Capture chuẩn trên
   Pi với CM108B của board.
2. In `output/vhf-rx-interface-1to1-print.pdf` ở tỉ lệ 100 % (tắt "Fit to page"), đo lại
   một cạnh board bằng thước, rồi đặt SM-LP-5001, cổng USB-C, trimmer 3314J và terminal
   MKDS thật lên để thử. Các footprint trên mới được so với datasheet, chưa thử với linh
   kiện thật.
3. Xuất Gerber và file khoan rồi mới đặt hàng.
