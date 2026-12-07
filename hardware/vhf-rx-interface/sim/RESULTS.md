# Kết quả mô phỏng PCB giao tiếp VHF RX (v0.2, phương án E2)

Sinh tự động bởi `python sim/run_sim.py` từ `vhf_rx_interface.sp`, chạy bằng Ansys Nexxim
(AEDT Student 2025 R2, chế độ batch). Đồ thị do AEDT vẽ và xuất ra `plots/`. **Đây là mô phỏng dựa trên datasheet cộng các giả
định dưới đây, chưa thay được việc đo mức thật trên UM380 và thử breadboard** (mục 7 của
[tài liệu khả thi](../../../docs/hardware/line-out-pcb-feasibility.md)).

## Điểm làm việc DC (α = 0,5)

| Đại lượng | Giá trị | Nhận xét |
| --- | --- | --- |
| Điện áp DC trên MICIN | 1.75 V | VREF nội của CM108B qua 10 kΩ |
| DC phía board của C2 (con chạy RV1) | 0.000 mV | C2 chặn hết VREF |
| Dòng DC qua cuộn sơ cấp T1 | 0.000 nA | Không có DC qua biến áp |

## Đáp tuyến (nguồn vi sai 1 V trên ngõ loa)

![AC](plots/ac_differential.jpg)

Đường cong: t1, t2, t3, t4 ứng với α = 0,05; 0,25; 0,5; 1.

| α (RV1) | Độ lợi 1 kHz | Mức ra / 1 V vào | Dải −3 dB |
| --- | --- | --- | --- |
| 0.05 | -57.3 dB | 1.4 mV | 19 Hz – 24.0 kHz |
| 0.25 | -43.5 dB | 6.7 mV | 18 Hz – 24.0 kHz |
| 0.5 | -37.7 dB | 13.1 mV | 18 Hz – 24.0 kHz |
| 1 | -32.0 dB | 25.0 mV | 17 Hz – 24.0 kHz |

Dải 300–3000 Hz nằm trọn trong dải −3 dB ở mọi vị trí trimmer. Cận dưới do C2 với trở vào
10 kΩ của MICIN; cận trên do điện cảm rò của T1 và tụ lọc RF C3.

## Common mode: lọt nhiễu từ mát tàu sang mát Pi

![Common mode](plots/common_mode.jpg)

| Tần số | Lọt ra MICIN (dB re 1 V) | So với tín hiệu vi sai ở α = 1 |
| --- | --- | --- |
| 0.05 kHz | -150.0 dB | -118.0 dB |
| 1 kHz | -136.3 dB | -104.3 dB |
| 10 kHz | -97.0 dB | -65.0 dB |
| 100 kHz | -69.9 dB | -37.8 dB |
| 1000 kHz | -63.5 dB | -31.5 dB |

Giá trị dưới −150 dB ghi là −150 dB: thấp hơn mức này chỉ còn là sai số số học.

Đường lọt duy nhất trong mô hình là điện dung giữa hai cuộn (50 pF, giả định). Ở tần số
âm thanh, nhiễu 50 Hz giữa hai mát gần như không qua được biến áp.

## Mức ra theo mức vào (1 kHz, α = 1, mức ra lớn nhất)

![Transient](plots/transient_levels.jpg)

Đường cong: t6, t7, t8, t9 ứng với 0,5; 1; 2,83; 6,3 Vrms vào (điện áp MICIN, gồm cả DC 1,75 V).

| Mức vào (ngõ loa) | Ra trên MICIN (RMS) | Ra trên MICIN (đỉnh–đỉnh) | So với thang ADC 2,88 Vpp (0 dB) |
| --- | --- | --- | --- |
| 0.5 Vrms | 12.5 mV | 35.3 mV | 1.2 % |
| 1 Vrms | 25.0 mV | 70.7 mV | 2.5 % |
| 2.83 Vrms | 70.6 mV | 200.0 mV | 6.9 % |
| 6.3 Vrms | 157.3 mV | 445.3 mV | 15.5 % |

Ở vị trí trimmer khác, mức ra tỉ lệ thuận với α (mạch tuyến tính, xem bảng đáp tuyến).

Thang 2,88 Vpp là ở độ lợi 0 dB. Bật mic boost (+12 hoặc +22 dB) hoặc tăng "Mic Capture
Volume" làm thang này nhỏ đi tương ứng, nên mức ghi phải chỉnh lại trên phần cứng thật.

## CM108B khởi động (VREF lên 1,75 V)

![VREF power-up](plots/vref_power_up.jpg)

Đường cong: t10 là MICIN, vr10 là VREF nội. ADC thấy hiệu MICIN − VREF.

Khi VREF lên, C2 nạp qua 10 kΩ của MICIN. Hiệu MICIN − VREF lớn nhất 1592 mV,
rồi giảm theo hằng số thời gian khoảng 11 ms (còn dưới 1 % sau khoảng 48 ms).
Station chỉ mở luồng thu sau khi Pi đã nhận thiết bị USB, lâu hơn khoảng này nhiều, nên
xung không vào bản ghi.

## Đề xuất giá trị

Ngoài bộ chia áp, phần còn lại của mạch (R1, T1, R2, tải) có độ lợi khoảng 0.58 lần ở 1 kHz.
Mức ra xấp xỉ:

```
V_MICIN ≈ V_loa × 0.58 × (α × 1 kΩ) / (R3 + 1 kΩ)
```

Giữ R1 = 100 Ω, R3 = 22 kΩ, RV1 = 1 kΩ cho bản đầu. Sau khi đo theo mục 7 (mức loa thật
và mức ghi thật qua CM108B trên board), chọn R3 sao cho mức loa lớn nhất thường dùng
rơi vào khoảng giữa hành trình trimmer (α ≈ 0,5) và vẫn dưới thang ADC ở độ lợi đã chọn.

## Giả định

- Ngõ loa UM380 là nguồn áp, trở nội 0,5 Ω, thả nổi (có thể là BTL).
- T1 theo datasheet SM-LP-5001: DCR 115 Ω mỗi cuộn, cảm kháng từ hoá 3,8 H, rò 6 mH,
  tổn hao lõi 7,5 kΩ, tỉ số 1:1. Không mô hình bão hoà lõi.
- Điện dung giữa hai cuộn 50 pF, chia đôi hai đầu. Datasheet không ghi; cần đo.
- MICIN của CM108B theo datasheet: trở vào 10 kΩ, tự phân cực về VREF 1,75 V, thang ADC
  2,88 Vpp ở 0 dB. Thời gian VREF lên (1 ms) là giả định.
- Linh kiện lý tưởng, không có ký sinh của PCB.
