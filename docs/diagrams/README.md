# Sơ đồ (draw.io)

Mọi sơ đồ dùng trong tài liệu và báo cáo đều nằm ở thư mục này. Mỗi sơ đồ có hai file:

- `<tên>.drawio`: bản gốc, mở bằng draw.io để sửa.
- `<tên>.drawio.png`: ảnh để chèn vào tài liệu. File này có nhúng sẵn bản `.drawio`,
  nên mở thẳng bằng draw.io cũng sửa được.

Tài liệu Markdown, báo cáo Word (`docs/word/`) và catalog (`docs/brochure/`) trỏ tới file
`.drawio.png` ở đây, không chép ảnh sang chỗ khác. Sửa xong file `.drawio` thì xuất lại
PNG bằng draw.io desktop (File → Export as → PNG, bật "Include a copy of my diagram",
zoom 200%) hoặc bằng CLI, rồi dựng lại tài liệu dùng nó:

```powershell
$drawio = "$env:LOCALAPPDATA\Programs\draw.io\draw.io.exe"
& $drawio -x -f png -e -s 2 -o vhf-rx-hardware-wiring.drawio.png vhf-rx-hardware-wiring.drawio
```

| Sơ đồ | Nội dung | Dùng ở |
| --- | --- | --- |
| `vhf-rx-pipeline` | Chuỗi xử lý RX trên Station: thu âm → tách câu → lưu WAV → gửi API → kết quả | Báo cáo ULMO VHF RX, Hình 1.1 |
| `vhf-rx-connection` | Kết nối hai lớp: phần cứng (VHF → USB SoundCard → Raspberry Pi 4) và phần mềm (Station → CommNav API → App) | Báo cáo ULMO VHF RX, Hình 2.1; catalog VHF RX |
| `vhf-rx-hardware-wiring` | Đi dây phần cứng RX: Uniden UM380 → K-28 → USB Sound Card 5HV2 → Raspberry Pi 4, kèm nguồn 13,8 V và các dây không dùng | Báo cáo ULMO VHF RX, Hình 2.2; lắp đặt Station RX |

## Nguồn số liệu và ảnh của `vhf-rx-hardware-wiring`

- Màu dây cáp phụ kiện UM380 (đỏ = loa ngoài +, xanh dương = loa ngoài −/GND, bảy dây
  còn lại không dùng) và yêu cầu loa ngoài ≥ 4 Ω, ≥ 10 W: sách hướng dẫn Uniden UM380,
  mục *Connecting accessories* và *Connecting to an External Speaker* (tr. 29–32).
  Bản PDF để ở `references/VHF_UM380om.pdf` trên máy.
- K-28: dây đỏ vào cực (+) loa, dây trắng vào cực (−), ra RCA, có núm chỉnh gain (theo mô
  tả sản phẩm của người bán).
- USB Sound Card 5HV2: jack vàng là Mic in, jack xanh lá là tai nghe (theo ký hiệu trên vỏ).
- Ảnh nhúng: UM380 lấy từ sách hướng dẫn (bìa và tr. 4); ảnh K-28 và 5HV2 là ảnh sản phẩm.

Ngưỡng `Mic Capture` 18/28 ghi trên sơ đồ là mức đã kiểm chứng trên Pi; khi đổi sang
SoundCard khác thì đo lại bằng `arecord` trước khi chốt.
