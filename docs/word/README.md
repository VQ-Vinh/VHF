# Báo cáo Word

Báo cáo kỹ thuật theo mẫu ULMO (ULMO-STD-DOC-001), dành cho nội bộ.

```
docs/word/
├── templates/ULMO-MAU-BAO-CAO-KY-THUAT.docx   mẫu báo cáo
├── build_ulmo_vhf_rx.py                       dựng báo cáo VHF RX từ mẫu
└── ULMO-BAO-CAO-VHF-RX-v0.1.docx              bản dựng ra
```

Mẫu và báo cáo `.docx` không lên git: repo public, còn tài liệu ULMO lưu hành nội bộ. Chỉ
script và README được theo dõi; máy khác muốn dựng thì chép mẫu vào `templates/` trước.

Dựng lại báo cáo sau khi sửa nội dung trong script hoặc sửa sơ đồ (cần `python-docx` và
`Pillow`):

```powershell
python docs/word/build_ulmo_vhf_rx.py
```

Đóng file trong Word trước khi chạy, nếu không script không ghi đè được. Script đọc mẫu
trong `templates/`, lấy hình từ [`docs/diagrams/`](../diagrams/README.md) và số liệu từ
`apps/linux/config/default.toml`. Mở file trong Word, chọn "Yes" khi được hỏi cập nhật
field để Mục lục và số trang đúng.

Hình 2.2 (sơ đồ đi dây) rộng nên được xoay ngang và đặt riêng một trang. Các ô
`[Cần điền]` là thông số phần cứng chưa đo, điền trước khi phát hành.
