# Catalog sản phẩm (brochure)

Tài liệu cuối cho người dùng: product catalog 2 trang A4, theo mẫu brochure AUCO của
Ulmo Vehicles. Khác với báo cáo kỹ thuật ở `docs/word/` (nội bộ, chi tiết), catalog chỉ
nói sản phẩm làm được gì và thông số chính.

```
docs/brochure/
├── vhf-rx-catalog.html   nguồn catalog VHF RX (sửa nội dung ở đây)
├── build_catalog.py      xuất HTML → PDF bằng Microsoft Edge headless
└── vhf-rx-catalog.pdf    bản xuất, không lên git
```

Xuất lại PDF sau khi sửa HTML hoặc sơ đồ:

```powershell
python docs/brochure/build_catalog.py
```

Mỗi trang là một `<section class="page">` cố định khổ A4, chân trang ghi sẵn
"Page x of 2"; nội dung dài hơn một trang thì phải tự chuyển sang trang sau. Hình lấy
thẳng từ `docs/diagrams/`. Ô ghi `[Cần điền]` là thông số phần cứng chưa đo, điền
trước khi gửi khách.
