# Dựng báo cáo ULMO cho VHF RX từ mẫu. Chạy: python docs/word/build_ulmo_vhf_rx.py
import copy
import re
from pathlib import Path

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm

HERE = Path(__file__).parent
SRC = HERE / "templates" / "ULMO-MAU-BAO-CAO-KY-THUAT.docx"
OUT = HERE / "ULMO-BAO-CAO-VHF-RX-v0.1.docx"
# Sơ đồ draw.io dùng chung cho mọi tài liệu: docs/diagrams/<tên>.drawio(.png)
FIG = HERE.parent / "diagrams"
TODO = "[Cần điền]"
W = nsdecls("w")

doc = docx.Document(SRC)
body = doc.element.body
els = list(body)
assert "CHƯƠNG 1" in "".join(t.text or "" for t in els[39].iter(qn("w:t"))), "mẫu đã đổi cấu trúc"

# Giữ nguyên bản các khối mẫu sẽ dùng lại trước khi xoá phần chính.
PROTO_FIG = copy.deepcopy(els[75])       # khung "[Chèn hình]" 1x1
PROTO_TEST_FIG = copy.deepcopy(els[99])
DRIVE_LINK = copy.deepcopy(els[73])      # link Drive BOM của dự án


# ── các khối dựng ─────────────────────────────────────────────────
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def runs(text, base=""):
    """**đậm**, `mã` → các w:r."""
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        rpr = base
        if part.startswith("**"):
            part, rpr = part[2:-2], base + "<w:b/><w:bCs/>"
        elif part.startswith("`"):
            part = part[1:-1]
            rpr = base + '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="22"/><w:szCs w:val="22"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{esc(part)}</w:t></w:r>')
    return "".join(out)


def P(xml):
    return parse_xml(f"<w:p {W}>{xml}</w:p>")


def h1(t):
    return P(f'<w:pPr><w:pStyle w:val="2"/><w:keepNext/></w:pPr>{runs(t)}')


def h2(t):
    return P(f'<w:pPr><w:pStyle w:val="3"/><w:keepNext/></w:pPr>{runs(t)}')


def para(t, keep=False):
    return P(f'<w:pPr>{"<w:keepNext/>" if keep else ""}<w:jc w:val="both"/></w:pPr>{runs(t)}')


def bullet(t):
    return P(f'<w:pPr><w:pStyle w:val="8"/></w:pPr><w:r><w:t>•</w:t></w:r><w:r><w:tab/></w:r>{runs(t)}')


def sub_bullet(t):
    return P(f'<w:pPr><w:pStyle w:val="8"/><w:ind w:left="1080" w:hanging="360"/></w:pPr>'
             f'<w:r><w:t>–</w:t></w:r><w:r><w:tab/></w:r>{runs(t)}')


CAP_RPR = '<w:i/><w:iCs/><w:color w:val="111827"/><w:sz w:val="24"/><w:szCs w:val="24"/>'


def cap_table(t):
    return P(f'<w:pPr><w:keepNext/><w:spacing w:before="80" w:after="60"/><w:jc w:val="center"/></w:pPr>'
             f'<w:r><w:rPr>{CAP_RPR}</w:rPr><w:t>{esc(t)}</w:t></w:r>')


def cap_fig(t):
    return P(f'<w:pPr><w:spacing w:before="80" w:after="60"/><w:jc w:val="center"/></w:pPr>'
             f'<w:r><w:rPr>{CAP_RPR}</w:rPr><w:t>{esc(t)}</w:t></w:r>')


def blank():
    return P('<w:pPr><w:spacing w:before="0" w:after="80"/></w:pPr>')


def code(lines):
    rpr = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Consolas" w:cs="Consolas"/><w:sz w:val="20"/><w:szCs w:val="20"/>'
    return [P(f'<w:pPr><w:pStyle w:val="9"/><w:spacing w:before="60" w:after="0"/></w:pPr>'
              f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{esc(l)}</w:t></w:r>') for l in lines.strip("\n").split("\n")]


BORDER = "".join(f'<w:{s} w:val="single" w:color="94A3B8" w:sz="4" w:space="0"/>'
                 for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
CELL_RPR = '<w:color w:val="111827"/><w:sz w:val="24"/><w:szCs w:val="24"/>'


def table(widths, header, rows, bold_first=False):
    assert sum(widths) == 9071 and all(len(r) == len(widths) for r in rows), header

    def cell(text, w, head, bold):
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if head else ""
        base = CELL_RPR + ("<w:b/><w:bCs/>" if head or bold else "")
        ps = "".join(f'<w:p><w:pPr><w:spacing w:before="20" w:after="20" w:line="264" w:lineRule="auto"/></w:pPr>'
                     f"{runs(line, base)}</w:p>" for line in text.split("\n"))
        return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="top"/></w:tcPr>{ps}</w:tc>'

    def row(cells, head):
        trpr = "<w:cantSplit/><w:tblHeader/>" if head else "<w:cantSplit/>"
        return (f"<w:tr><w:trPr>{trpr}</w:trPr>"
                + "".join(cell(c, w, head, bold_first and i == 0 and not head) for i, (c, w) in enumerate(zip(cells, widths)))
                + "</w:tr>")

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    return parse_xml(
        f'<w:tbl {W}><w:tblPr><w:tblStyle w:val="6"/><w:tblW w:w="9071" w:type="dxa"/><w:tblInd w:w="0" w:type="dxa"/>'
        f'<w:tblBorders>{BORDER}</w:tblBorders><w:tblLayout w:type="fixed"/>'
        f'<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
        f'<w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid}</w:tblGrid>'
        + row(header, True) + "".join(row(r, False) for r in rows) + "</w:tbl>")


def image(name, width_cm=16, rotate=False):
    p = doc.add_paragraph()  # add_picture cần một paragraph thật của document
    p.alignment = 1
    p.paragraph_format.keep_with_next = True
    if rotate:
        # Sơ đồ ngang quá rộng cho khổ dọc: xoay 90° và cho chiếm trọn một trang
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.open(FIG / name).rotate(90, expand=True).save(buf, "PNG")
        buf.seek(0)
        p.paragraph_format.page_break_before = True
        p.add_run().add_picture(buf, height=Cm(22))
    else:
        p.add_run().add_picture(str(FIG / name), width=Cm(width_cm))
    el = p._p
    el.getparent().remove(el)
    return el


def placeholder(proto, text):
    el = copy.deepcopy(proto)
    ts = [t for t in el.iter(qn("w:t"))]
    ts[-1].text = text
    for t in ts[1:-1]:
        t.text = ""
    return el


# ── bìa và phần đầu ───────────────────────────────────────────────
def set_text(el, old, new):
    for t in el.iter(qn("w:t")):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            return
    raise AssertionError(f"không thấy {old!r}")


set_text(els[4], "THIẾT KẾ VÀ TÍCH HỢP THÀNH PHẦN", "THU VÀ XỬ LÝ ÂM THANH VHF")
set_text(els[4], "VÀO HỆ THỐNG", "TRÊN RASPBERRY PI 4")
set_text(els[6], "[ĐỔI TÊN DỰ ÁN / THÀNH PHẦN TẠI ĐÂY]", "VHF COMPONENT — COMMNAV MODULE (RX)")
set_text(els[11], "v1.0", "v0.1")

for p in doc.sections[2].header.paragraphs:
    for r in p.runs:
        r.text = r.text.replace("[Tên Dự Án / Thành Phần]", "VHF Component (RX)")
assert "VHF Component" in doc.sections[2].header.paragraphs[0].text


def set_cell(c, text):
    p = c.paragraphs[0]
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if p.runs:
        p.runs[0].text = text
        rpr = p.runs[0]._r.find(qn("w:rPr"))
        if rpr is not None and rpr.find(qn("w:rFonts")) is not None:
            rpr.remove(rpr.find(qn("w:rFonts")))
    else:
        p.add_run(text)


info = doc.tables[1]
for row, val in zip(info.rows[1:], [
    "VHF Component — CommNav Module (thu RX)", "Võ Quang Vinh", TODO, TODO,
    "04/12/2026", "04/12/2026", "v0.1", TODO,
]):
    set_cell(row.cells[1], val)

hist = doc.tables[2]
for c, v in zip(hist.rows[1].cells, ["v0.1", "04/12/2026", "Võ Quang Vinh",
                                     "Bản thảo đầu: phạm vi RX, kết nối hai lớp, dữ liệu trả ra"]):
    set_cell(c, v)
hist._tbl.remove(hist.rows[2]._tr)

ABBR = [
    ("ALSA", "Advanced Linux Sound Architecture", "Tầng âm thanh của Linux, nơi `arecord` đọc dữ liệu từ SoundCard"),
    ("API", "Application Programming Interface", "Giao diện trao đổi dữ liệu; ở đây là CommNav API"),
    ("BOM", "Bill of Materials", "Bảng kê vật tư phần cứng"),
    ("GPIO", "General-Purpose Input/Output", "Chân vào/ra số của Raspberry Pi"),
    ("HTTPS", "HTTP over TLS", "HTTP có mã hoá, dùng giữa Station và CommNav API"),
    ("JSON", "JavaScript Object Notation", "Định dạng dữ liệu cấu trúc khóa-giá trị"),
    ("PCM", "Pulse-Code Modulation", "Âm thanh số chưa nén, ở đây là mẫu 16 bit"),
    ("Pi 4", "Raspberry Pi 4 Model B", "Máy tính nhúng chạy UlmoOS và CommNav Module"),
    ("RX", "Receive", "Chiều thu; chiều phát (TX) đã gỡ khỏi sản phẩm"),
    ("UAC", "USB Audio Class", "Lớp thiết bị âm thanh USB, Linux có sẵn driver"),
    ("USB", "Universal Serial Bus", "Bus nối SoundCard với Pi 4"),
    ("VAD", "Voice Activity Detection", "Nhận biết đoạn có tiếng nói để cắt câu"),
    ("VHF", "Very High Frequency", "Dải 30–300 MHz; máy bộ đàm hàng hải dùng dải 156–162 MHz"),
    ("WAV", "Waveform Audio File Format", "File âm thanh PCM có header"),
]
abbr = doc.tables[3]
proto_row = abbr.rows[1]._tr
for r in list(abbr.rows)[1:]:
    abbr._tbl.remove(r._tr)
for a in ABBR:
    tr = copy.deepcopy(proto_row)
    abbr._tbl.append(tr)
    for c, v in zip(abbr.rows[-1].cells, a):
        set_cell(c, v)

SUMMARY = (
    "Báo cáo mô tả thành phần VHF RX của dự án CommNav Module: thu âm thanh từ máy bộ đàm VHF hàng hải, cắt thành từng câu, "
    "gửi lên CommNav API để chuyển thành văn bản và dịch, rồi trả kết quả về ứng dụng của người vận hành. "
    "Phần cứng gồm máy VHF, một USB SoundCard và máy tính nhúng Raspberry Pi 4 chạy UlmoOS. Âm thanh analog từ "
    "ngõ ra của máy VHF đi vào SoundCard, được số hoá thành PCM 16 bit, 48 kHz và truyền sang Pi 4 qua USB 2.0 theo "
    "chuẩn USB Audio Class; Pi 4 đọc dữ liệu qua ALSA bằng arecord. Trên Pi 4, dịch vụ CommNav Module dùng VAD Silero "
    "để cắt câu, lưu mỗi câu thành một file WAV, ký yêu cầu bằng Ed25519 và gửi qua HTTPS. Kết quả trả về là bản tin "
    "JSON gồm ngôn ngữ phát hiện được, lời nói đã chép, bản dịch và độ tin cậy; WAV và JSON được giữ trên thẻ nhớ "
    "14 ngày. Thử trên Pi cho thấy thu bằng arecord giữ đủ 15 giây âm thanh, trong khi PortAudio chỉ giữ được "
    "khoảng 4,7 giây, nên Station chỉ dùng arecord. Chiều phát (TX) đã được gỡ khỏi sản phẩm vì luật "
    "hàng hải không cho phép can thiệp vào mạch phát của máy VHF."
)
sp = els[25]
for r in list(sp.iter(qn("w:r")))[1:]:
    r.getparent().remove(r)
r0 = next(sp.iter(qn("w:r")))
rpr = r0.find(qn("w:rPr"))
if rpr is not None:
    r0.remove(rpr)
r0.find(qn("w:t")).text = SUMMARY
if sp.find(qn("w:pPr")) is None:
    sp.insert(0, parse_xml(f'<w:pPr {W}><w:jc w:val="both"/></w:pPr>'))

for el, text in ((els[36], "Bảng biểu: Bảng 1.1, Bảng 2.1–2.6, Bảng 3.1, Bảng 4.1, Bảng B.1."),
                 (els[37], "Hình ảnh: Hình 1.1 (chuỗi xử lý RX), Hình 2.1 (sơ đồ kết nối hai lớp), "
                           "Hình 2.2 (sơ đồ đấu nối phần cứng), Hình 4.1 (ảnh chạy thực tế).")):
    rs = list(el.iter(qn("w:r")))
    for r in rs[2:]:
        r.getparent().remove(r)
    el.append(parse_xml(f"<w:r {W}><w:t xml:space=\"preserve\">{esc(text)}</w:t></w:r>"))

for el in (els[28], els[35]):
    body.remove(el)
# Đoạn kết field Mục lục rỗng: thu nhỏ để không tràn sang một trang trắng.
toc_end = list(els[27].iter(qn("w:p")))[-1]
toc_end.remove(toc_end.find(qn("w:pPr")))
toc_end.insert(0, parse_xml(f'<w:pPr {W}><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>'
                            '<w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr></w:pPr>'))

# ── phần chính ────────────────────────────────────────────────────
for el in els[39:124]:
    body.remove(el)

C = []  # các phần tử theo thứ tự
add = C.append
ext = C.extend

# Chương 1
add(h1("CHƯƠNG 1. TỔNG QUAN THÀNH PHẦN"))
add(h2("1.1. Mô tả thành phần và mục tiêu sử dụng"))
add(para("Thành phần VHF RX nghe kênh VHF hàng hải đang trực và chuyển lời nói thành văn bản kèm bản dịch, để người "
         "vận hành đọc lại được cả khi nghe không rõ hoặc không hiểu ngôn ngữ của bên gọi. Station chạy không cần "
         "người thao tác tại chỗ: khi được bật RX từ ứng dụng, nó tự thu, tự cắt câu và tự gửi đi xử lý. "
         "Hình 1.1 là chuỗi xử lý; Bảng 1.1 là thông số chính."))
add(image("vhf-rx-pipeline.drawio.png"))
add(cap_fig("Hình 1.1. Chuỗi xử lý RX trên CommNav Module."))
add(cap_table("Bảng 1.1. Thông số chính của thành phần."))
add(table([3000, 6071], ["Thông số", "Giá trị"], [
    ["Máy tính nhúng", "Raspberry Pi 4 Model B, UlmoOS (Debian Bookworm, arm64)"],
    ["Thiết bị thu âm", f"USB SoundCard theo chuẩn USB Audio Class; model {TODO}"],
    ["Định dạng thu", "PCM `S16_LE`, 1 kênh, 48 kHz, khung 2048 mẫu"],
    ["Cắt câu (VAD)", "Silero, ngưỡng 0,3; tiếng nói tối thiểu 300 ms; im lặng 1 500 ms thì chốt câu; "
                     "một câu dài tối đa 15 000 ms"],
    ["Phần mềm", "Dịch vụ systemd `prana-station`, chạy dưới user `prana-elex`, cài bằng gói .deb"],
    ["Kết nối mạng", "HTTPS tới CommNav API (Google Cloud Run); cần Internet để có lời chép và bản dịch"],
    ["Ngôn ngữ", "Nguồn tự nhận diện; đích mặc định tiếng Anh (`en`), đổi được từ ứng dụng"],
    ["Lưu cục bộ", "WAV và JSON trong `/var/lib/prana-elex/VHF_Storage`, giữ 14 ngày, dọn mỗi 24 giờ"],
    ["Nguồn cấp", "Pi 4: 5 V, khoảng 3 A qua cổng USB-C riêng (không lấy nguồn 12 V của tàu); SoundCard lấy 5 V từ cổng USB"],
], bold_first=True))
add(blank())
add(h2("1.2. Phạm vi tích hợp và yêu cầu đáp ứng"))
add(bullet("**Phạm vi đầu vào:** tín hiệu âm thanh analog từ ngõ ra của máy VHF, đi qua USB SoundCard; lệnh "
           "START/STOP RX, chọn thiết bị thu và ngôn ngữ đích gửi từ ứng dụng qua CommNav API."))
add(bullet("**Phạm vi đầu ra:** bản tin JSON kết quả RX (ngôn ngữ, lời chép, bản dịch, độ tin cậy) về ứng dụng qua "
           "CommNav API; file WAV và JSON trên thẻ nhớ của Pi 4; heartbeat trạng thái mỗi 5 giây."))
add(bullet("**Khả năng đáp ứng yêu cầu hệ thống:** chạy như một dịch vụ systemd trên UlmoOS, tự khởi động cùng "
           "máy, không cần màn hình hay bàn phím; mỗi Station có khoá Ed25519 riêng nên API biết chính xác bản tin "
           "đến từ thiết bị nào."))
add(bullet("**Đã gỡ khỏi sản phẩm:** chiều phát TX. Luật hàng hải không cho phép can thiệp vào mạch phát "
           "của máy VHF, nên mã nguồn phát và điều khiển chân phát đã bị xoá; Station không dùng GPIO."))

# Chương 2
add(h1("CHƯƠNG 2. THIẾT KẾ KẾT NỐI, GIAO THỨC VÀ DỮ LIỆU"))
add(h2("2.1. Chuẩn kết nối vật lý và đầu cắm (Connector)"))
add(para("Kết nối có hai lớp. **Lớp 1** là đường âm thanh vật lý từ máy VHF vào Pi 4. **Lớp 2** là dữ liệu do phần "
         "mềm CommNav Module tạo ra và gửi đi. Hình 2.1 vẽ cả hai lớp; giao thức ghi trên mũi tên."))
add(para("USB SoundCard và USB 2.0 không phải hai đường riêng: SoundCard là thiết bị, còn USB 2.0 [2] là chuẩn bus "
         "nó dùng để cắm vào Pi 4. SoundCard tự khai báo là thiết bị USB Audio Class [3], nên Linux nhận ngay bằng "
         "driver `snd-usb-audio` có sẵn và đưa lên ALSA như một card âm thanh, không cần cài driver riêng."))
add(image("vhf-rx-connection.drawio.png"))
add(cap_fig("Hình 2.1. Sơ đồ khối kết nối thành phần vào hệ thống."))
add(cap_table("Bảng 2.1. Đặc tả chuẩn kết nối vật lý và đầu cắm sử dụng."))
add(table([3000, 6071], ["Hạng mục kết nối", "Thông số thiết kế của thành phần"], [
    ["Chuẩn giao tiếp vật lý", "Máy VHF → SoundCard: âm thanh analog\nSoundCard → Pi 4: USB 2.0"],
    ["Loại đầu cắm (Connector)", "Phía máy VHF: dây đỏ / xanh dương của cáp phụ kiện (ngõ loa ngoài) nối vào bộ K-28, ra RCA\nPhía SoundCard: jack 3,5 mm Mic in (vàng)\nPhía Pi 4: cổng USB-A"],
    ["Lớp thiết bị USB", "USB Audio Class; Linux nhận qua `snd-usb-audio`, hiện thành `hw:<card>,<device>` trong ALSA"],
    ["Tốc độ và băng thông", "Chế độ Full-Speed hay High-Speed tuỳ model " + TODO + "; luồng thu "
                             "48 000 mẫu/s × 2 byte × 1 kênh = 96 kB/s, rất nhỏ so với bus"],
    ["Nguồn cấp", f"SoundCard lấy 5 V từ bus USB; dòng tiêu thụ {TODO}"],
    ["Mức tín hiệu", f"Ngõ loa ngoài của UM380 là mức loa (tải ≥ 4 Ω, ≥ 10 W [8]); K-28 hạ xuống mức line, có núm chỉnh gain. Gain thu `Mic Capture` 18/28 (khoảng +15 dB), lưu bằng `alsactl store`; mức đo thực tế trên 5HV2 {TODO}"],
], bold_first=True))
add(blank())
add(h2("2.2. Đặc tả giao thức và bảng thông số Phần mềm"))
add(cap_table("Bảng 2.2. Thông số giao thức truyền thông."))
add(table([3000, 6071], ["Thông số giao thức", "Giá trị cấu hình / Đặc tả"], [
    ["Lớp 1 — thu âm", "ALSA [4]: `arecord -q -D hw:<card>,<device> -t raw -f S16_LE -c 1 -r 48000`; "
                      "Station đọc PCM thô từ stdout. Không dùng PortAudio trên Pi."],
    ["Lớp 2 — giao thức", "HTTPS [6], REST. Âm thanh gửi dạng `multipart/form-data` tới "
                         "`POST /v1/stations/{id}/audio/process`; kết quả trả về là JSON"],
    ["Xác thực", "Mỗi yêu cầu ký Ed25519 [5] qua các header `X-Station-ID`, `X-Request-ID`, `X-Timestamp`, "
                "`X-Signature`; chuỗi ký gồm method, path, request_id, timestamp và SHA-256 của nội dung. "
                "Đồng hồ lệch quá 300 s thì bị từ chối"],
    ["Chu kỳ", "Heartbeat 5 s; đọc lệnh (desired-state) 2 s; quét thiết bị âm thanh 30 s; làm mới ghép nối 9 phút"],
    ["Thời gian chờ", "Xử lý một đoạn âm thanh: 150 s; lệnh điều khiển: 30–60 s"],
    ["Thử lại", "Sau 2, 4, 8 s, hoặc theo `retry_after` của server. `request_id` tính từ Station, phiên, số thứ "
               "tự và SHA-256 của file, nên gửi lại không bị xử lý hai lần"],
    ["Ngưỡng offline", "API coi Station là offline khi quá 15 s không nhận heartbeat"],
], bold_first=True))
add(blank())
add(cap_table("Bảng 2.3. Bảng đặc tả các kênh dữ liệu và lệnh điều khiển."))
add(table([1700, 1600, 1800, 2100, 1871],
          ["Tên kênh / lệnh", "Hướng", "Kiểu dữ liệu", "Dải giá trị & giới hạn", "Ngưỡng cảnh báo"], [
    ["Âm thanh RX", "Station → API", "WAV, PCM16 mono", "Mỗi đoạn ≤ 15 s, có ≥ 300 ms tiếng nói", "`NETWORK_ERROR`: giữ WAV cục bộ"],
    ["Kết quả RX", "API → Station, App", "JSON", "`confidence` 0–1", "`error` khác null"],
    ["Heartbeat", "Station → API", "JSON, mỗi 5 s", "`capture_state`: idle, listening, recording, error", "> 15 s không có: offline"],
    ["START / STOP RX", "App → API → Station", "desired-state có số thế hệ", "running / stopped", "`command_failed_generation`, `command_error`"],
    ["Chọn thiết bị thu", "App → API → Station", "id thiết bị, chế độ thu", "Thiết bị Station đã báo trong capabilities", "`AUDIO_INPUT_DEVICE_NOT_FOUND`"],
    ["Ngôn ngữ đích", "App → API → Station", "Mã ngôn ngữ", "Mặc định `en`", "—"],
]))
add(blank())
add(h2("2.3. Định dạng dữ liệu trả ra"))
add(para("Dữ liệu trả ra ở lớp 2 là JSON, mã UTF-8, mỗi câu một bản tin. Sau khi nhận kết quả từ API, Station lưu "
         "bản tin vào `VHF_Storage/RX/results/YYYY/MM/DD/`, cùng tên với file WAV. Ví dụ:", keep=True))
ext(code('''
{
  "audio_file": "20261204_091512_0007.wav",
  "detected_language": "vi",
  "transcript_raw": "tàu hải phòng một gọi đài cảng nghe rõ trả lời",
  "transcript_restored": "Tàu Hải Phòng 1 gọi đài cảng, nghe rõ trả lời.",
  "translation": "Hai Phong 1 calling port control, over.",
  "target_language": "en",
  "confidence": 0.87,
  "timestamp": "2026-12-04T09:15:12.418302+00:00",
  "error": null
}
'''))
add(blank())
add(para("**Điểm bàn giao cho Matrix OS.** Module tầng Connect của Ulmo đọc trực tiếp các file JSON này trong "
         "`/var/lib/prana-elex/VHF_Storage/RX/results/`; Station không mở cổng hay API cục bộ. File được ghi "
         "nguyên vẹn (ghi `.tmp` rồi đổi tên); `timestamp` luôn là ISO-8601 có múi giờ để ghép với GPS; "
         "`error` khác null nghĩa là chỉ có audio (ví dụ mất mạng), và khi gửi lại thành công Station ghi đè "
         "đúng file đó. User chạy module cần thuộc group `prana-elex` để có quyền đọc. Chi tiết: "
         "`docs/operations/os-integration.md`, mục 7."))
add(blank())
add(para("Ánh xạ trạng thái của Station sang mức trạng thái chung của hệ thống:", keep=True))
add(cap_table("Bảng 2.4. Ánh xạ trạng thái Station."))
add(table([1800, 2900, 4371], ["Mức trạng thái", "Dấu hiệu từ Station", "Ý nghĩa"], [
    ["good", "`capture_state` = listening / recording", "Đang thu bình thường"],
    ["info", "`capture_state` = idle", "RX đã dừng theo lệnh"],
    ["stale", "Quá 15 s không có heartbeat", "Station tắt, mất mạng hoặc treo"],
    ["critical", "`capture_state` = error, hoặc `retrying` kéo dài", "Lỗi thu âm hoặc lỗi gửi; xem `error` và `retry_code`"],
]))
add(blank())
add(h2("2.4. Đặc tả Phần cứng: BOM, Schematic và Đấu nối"))
add(para("**a) Bảng kê vật tư (BOM):**", keep=True))
add(DRIVE_LINK)
add(cap_table("Bảng 2.5. Bảng kê vật tư."))
add(table([700, 2300, 2700, 700, 2671], ["STT", "Linh kiện", "Model / Mã", "SL", "Ghi chú"], [
    ["1", "Máy tính nhúng", "Raspberry Pi 4 Model B", "1", "Chạy UlmoOS; PCB giao tiếp bắt chồng lên qua 4 lỗ ốc"],
    ["2", "USB SoundCard", "USB Sound Card 5HV2 (7.1)", "1", "USB Audio Class; dùng jack Mic in"],
    ["3", "Bộ chuyển line out", "K-28 (High To Low Converter)", "1", "Mức loa → RCA; dây đỏ (+), dây trắng (−)"],
    ["4", "Cáp âm thanh", "Cáp RCA → jack 3,5 mm", "1", "Từ RCA L của K-28 vào Mic in"],
    ["5", "Máy VHF hàng hải", "Uniden UM380", "1", "Lấy tín hiệu từ cáp phụ kiện (ACC)"],
    ["6", "Thẻ nhớ / eMMC", TODO, "1", "Chứa hệ điều hành và VHF_Storage"],
    ["7", "Vỏ hộp", TODO, "1", "Đang vẽ (08–10/12)"],
]))
add(blank())
add(para("**b) Sơ đồ đấu nối (Wiring) & Bảng đấu nối chân (Pinout):**", keep=True))
add(para("Tín hiệu lấy từ ngõ loa ngoài của máy VHF: trong cáp phụ kiện 9 dây của UM380 chỉ dùng dây đỏ (loa ngoài +) "
         "và dây xanh dương (loa ngoài −, GND) [8]; bảy dây còn lại bọc cách điện riêng. Bộ K-28 hạ mức loa xuống mức "
         "line, đưa ra RCA rồi vào jack Mic in của USB Sound Card 5HV2. Chỉ thu, không nối micro hay PTT. "
         "Hình 2.2 xoay ngang để đọc được chữ."))
add(image("vhf-rx-hardware-wiring.drawio.png", rotate=True))
add(cap_fig("Hình 2.2. Sơ đồ đấu nối phần cứng RX: UM380 → K-28 → USB Sound Card 5HV2 → Raspberry Pi 4."))
add(cap_table("Bảng 2.6. Bảng ánh xạ đấu nối chân đầu cắm (Wiring Pinout)."))
add(table([1500, 1500, 1300, 2300, 2471], ["Chân (Pin)", "Tín hiệu", "Màu dây", "Đấu nối tới", "Mức điện áp / Chức năng"], [
    ["USB pin 1", "VBUS", "Đỏ", "Cổng USB của Pi 4", "5 V, nguồn cho SoundCard"],
    ["USB pin 2", "D−", "Trắng", "Cổng USB của Pi 4", "Dữ liệu vi sai"],
    ["USB pin 3", "D+", "Xanh lá", "Cổng USB của Pi 4", "Dữ liệu vi sai"],
    ["USB pin 4", "GND", "Đen", "Cổng USB của Pi 4", "0 V"],
    ["ACC – dây đỏ", "Loa ngoài (+)", "Đỏ", "K-28, dây đỏ", "Mức loa, tải ≥ 4 Ω"],
    ["ACC – dây xanh dương", "Loa ngoài (−)", "Xanh dương", "K-28, dây trắng", "GND của ngõ loa"],
    ["ACC – 7 dây còn lại", "NMEA, GND, shield", "Vàng, xanh lá, trắng, nâu, cam, đen, trần", "Không nối", "Bọc cách điện từng dây"],
    ["K-28 – RCA L", "Line out", "Cáp RCA", "Jack Mic in (vàng) của 5HV2", "Mức line, chỉnh bằng núm gain"],
    ["Jack 3,5 mm – Tip / Sleeve", "Audio / GND", "Cáp RCA → 3,5 mm", "Mic in của SoundCard", "Thu mono 48 kHz"],
]))
add(blank())
add(para(f"Tài liệu hãng đính kèm: hướng dẫn sử dụng máy VHF Uniden UM380 [8]; datasheet USB Sound Card 5HV2 {TODO}."))

# Chương 3
add(h1("CHƯƠNG 3. CẤU HÌNH VẬN HÀNH VÀ AN TOÀN"))
add(h2("3.1. Tham số cấu hình chính"))
add(para("Cấu hình nằm trong file TOML của Station. Các khối liên quan đến RX (bản đầy đủ ở Phụ lục A):", keep=True))
ext(code('''
[audio]
capture_mode = "device"
sample_rate  = 48000      # Hz
channels     = 1
dtype        = "int16"
frame_size   = 2048       # mẫu mỗi khung

[vad]
backend                 = "silero"
min_speech_duration_ms  = 300
min_silence_duration_ms = 1500
max_segment_duration_ms = 15000
threshold               = 0.3

[backend]
timeout_seconds = 150

[storage]
retention_days         = 14
cleanup_interval_hours = 24
'''))
add(blank())
add(para("Gain thu là thông số phần cứng, phải đặt trên từng board vì lúc build image chưa có card. Trước khi đổi "
         "mức chuẩn 18/28, ghi một mẫu `arecord` thô và đo clipping:", keep=True))
ext(code('''
amixer -c <card> cset name='Mic Capture Volume' 18
sudo alsactl store <card>
'''))
add(blank())
add(h2("3.2. Xử lý sự cố và an toàn vận hành"))
add(cap_table("Bảng 3.1. Ma trận xử lý sự cố và an toàn vận hành."))
add(table([2200, 3871, 3000], ["Tình huống vận hành / sự cố", "Cơ chế xử lý của thành phần", "Trạng thái báo ra"], [
    ["Vừa cấp nguồn", "systemd khởi động `prana-station`; Station làm mới ghép nối, gửi danh sách thiết bị, chờ lệnh START", "`capture_state` = idle"],
    ["Chưa ghép nối hoặc bị thu hồi", "Không gửi âm thanh; chờ ghép lại từ ứng dụng", "`STATION_NOT_PAIRED`, `STATION_REVOKED`, `DEVICE_REVOKED`"],
    ["Mất mạng khi gửi", "Thử lại sau 2, 4, 8 s; hết lượt thì giữ WAV trên thẻ nhớ; vẫn tiếp tục thu", "`retrying`, `retry_code` = `NETWORK_ERROR`"],
    ["Rút SoundCard hoặc `arecord` thoát bất thường", "Ghi log và báo lỗi; không chuyển sang PortAudio", "`AUDIO_DEVICE_UNAVAILABLE`, `capture_state` = error"],
    ["Chọn thiết bị không còn tồn tại", "Từ chối lệnh START", "`AUDIO_INPUT_DEVICE_NOT_FOUND`, `STATION_RX_START_FAILED`"],
    ["Đồng hồ lệch quá 300 s", "API từ chối chữ ký. Pi 4 không có RTC nên phải có NTP trước khi chạy", "Yêu cầu bị từ chối, xem log"],
    ["Hết hạn mức hoặc server bận", "Chờ theo `retry_after` rồi thử lại", "`RATE_LIMITED`, `DAILY_QUOTA_EXCEEDED`, `MONTHLY_QUOTA_EXCEEDED`, `SERVICE_BUSY`, `SUBSCRIPTION_INACTIVE`"],
    ["Mất heartbeat quá 15 s", "Ứng dụng hiện Station offline", "stale"],
    ["Thẻ nhớ đầy dần", "Tự xoá WAV/JSON quá 14 ngày, chạy mỗi 24 giờ", "—"],
]))
add(blank())

# Chương 4
add(h1("CHƯƠNG 4. KẾT QUẢ KIỂM THỬ VÀ NGHIỆM THU"))
add(h2("4.1. Kịch bản và kết quả kiểm thử"))
add(cap_table("Bảng 4.1. Tổng hợp kết quả kiểm thử thành phần."))
add(table([700, 1850, 1850, 1800, 1771, 1100],
          ["STT", "Hạng mục kiểm thử", "Điều kiện thực hiện", "Kết quả kỳ vọng", "Thực tế", "Trạng thái"], [
    ["1", "Thu liên tục bằng `arecord`", "Pi + USB SoundCard, ghi 15 s", "Giữ đủ 15 s PCM", "`arecord` đủ 15 s; PortAudio chỉ khoảng 4,7 s", "Đạt"],
    ["2", "Mức gain thu", "`Mic Capture` 18/28", "Không clipping, tiếng rõ", "Chốt làm mức chuẩn, lưu bằng `alsactl`", "Đạt"],
    ["3", "Kiểm thử tự động", "pytest và flutter test, 04/12/2026", "Không có lỗi", "pytest 192 + 70 test; Flutter 228 test", "Đạt"],
    ["4", "Danh sách thiết bị trên Windows Station", "Cắm USB SoundCard vào laptop", "Chỉ một mục WASAPI cho mỗi ngõ vào, loopback tách riêng", "Đúng như kỳ vọng", "Đạt"],
    ["5", "Mất mạng khi đang thu", "Ngắt mạng 1–2 phút", "Không mất WAV, thu tiếp khi có mạng", TODO, "Chưa test"],
    ["6", "Rút USB khi đang thu", "Rút SoundCard lúc đang ghi", "Báo `capture_state` = error, không treo", TODO, "Chưa test"],
    ["7", "Chạy dài", "24 giờ trên kênh thật", "Không mất đoạn, bộ nhớ ổn định", TODO, "Chưa test"],
    ["8", "Độ trễ đầu–cuối", "Từ lúc hết câu tới lúc ứng dụng hiện bản dịch", TODO, TODO, "Chưa test"],
]))
add(blank())
add(placeholder(PROTO_TEST_FIG, "Chèn ảnh Station và ứng dụng khi chạy với máy VHF thật."))
add(cap_fig("Hình 4.1. Ảnh minh họa kết quả vận hành thực tế."))
add(h2("4.2. Checklist nghiệm thu và hướng phát triển"))
add(bullet("[x] Đã có đặc tả chuẩn kết nối, giao thức và định dạng dữ liệu trả ra (Chương 2)."))
add(bullet("[ ] Chưa đủ BOM, Schematic, Pinout và Datasheet: đang đi lại dây, vẽ lại mạch (04–08/12) và vẽ vỏ (08–10/12)."))
add(bullet("[ ] Chưa chạy các mục 5–8 của Bảng 4.1."))
add(bullet("**Hạn chế & hướng phát triển:**"))
for t in [
    "Chiều phát TX đã gỡ khỏi sản phẩm vì luật hàng hải không cho can thiệp mạch phát của máy VHF.",
    "Cần Internet: mất mạng thì Station vẫn thu và lưu WAV nhưng không có lời chép, bản dịch.",
    "UlmoOS chưa có stage `05-prana` trong pi-gen; hiện cài bằng gói .deb. Dashboard ulmo-core chưa hiện trạng thái VHF.",
    "Việc tiếp theo (11–14/12): đưa dữ liệu ra ngoài qua dây USB 2.0 để hệ thống UlmoOS dùng trực tiếp, không phải đi qua Cloud.",
]:
    add(sub_bullet(t))

# Tài liệu tham khảo
add(h1("TÀI LIỆU THAM KHẢO"))
for t in [
    "[1] Ulmo Robotics, *Quy định Trình bày Tài liệu & Yêu cầu Tích hợp vào Hệ thống (ULMO-STD-DOC-001)*, 2026.",
    "[2] USB Implementers Forum, *Universal Serial Bus Specification*, Revision 2.0, Apr. 2000.",
    "[3] USB Implementers Forum, *Universal Serial Bus Device Class Definition for Audio Devices*, Release 1.0, Mar. 1998.",
    "[4] ALSA Project, \"arecord(1) — command-line sound recorder for ALSA soundcard driver,\" alsa-utils manual page.",
    "[5] S. Josefsson and I. Liusvaara, \"Edwards-Curve Digital Signature Algorithm (EdDSA),\" RFC 8032, IETF, Jan. 2017.",
    "[6] R. Fielding, M. Nottingham, and J. Reschke, \"HTTP Semantics,\" RFC 9110, IETF, Jun. 2022.",
    "[7] Silero Team, \"Silero VAD: pre-trained enterprise-grade Voice Activity Detector,\" GitHub repository snakers4/silero-vad.",
    "[8] Uniden, *UM380 Waterproof DSC Marine Radio — Owner's Manual*, mục Connecting accessories và Connecting to an External Speaker.",
]:
    # *nghiêng* cho tên tài liệu
    parts = re.split(r"\*([^*]+)\*", t)
    xml = "".join(runs(s) if i % 2 == 0 else runs(s, "<w:i/><w:iCs/>") for i, s in enumerate(parts))
    add(P(f'<w:pPr><w:pStyle w:val="8"/></w:pPr><w:r><w:t>•</w:t></w:r><w:r><w:tab/></w:r>{xml}'))

# Phụ lục
add(h1("PHỤ LỤC"))
add(h2("Phụ lục A. Cấu trúc bản tin / Cấu hình chi tiết"))
add(para("Heartbeat Station gửi mỗi 5 giây:", keep=True))
ext(code('''
{
  "capture_state": "listening",
  "session_id": "session_20261204_091044",
  "sequence": 7,
  "app_version": "1.2.0",
  "observed_generation": 12,
  "command_failed_generation": null,
  "command_error": null,
  "target_language": "en",
  "active_capture_mode": "device",
  "active_audio_device_id": "hw:3,0",
  "error": null,
  "retrying": false,
  "retry_code": null,
  "retry_attempt": 0,
  "active_timezone": "Asia/Ho_Chi_Minh"
}
'''))
add(blank())
add(para("File cấu hình mặc định của Station Linux (`apps/linux/config/default.toml`):", keep=True))
cfg = (HERE.parents[1] / "apps/linux/config/default.toml").read_text(encoding="utf-8")
cfg = re.sub(r'google_oauth_client_id = ".*"', 'google_oauth_client_id = "…"', cfg)
ext(code(cfg))
add(blank())
add(h2("Phụ lục B. Bảng số liệu đo đạc / Phiếu kiểm tra chi tiết"))
add(para("Dùng bảng dưới khi chạy các mục 5–8 của Bảng 4.1. `audio_rms`, `peak` và `clipping_ratio` đo trên file WAV "
         "do Station lưu; độ trễ tính từ lúc hết câu tới lúc ứng dụng hiện bản dịch.", keep=True))
add(cap_table("Bảng B.1. Phiếu đo kiểm."))
add(table([800, 1500, 1100, 1200, 1000, 1300, 1100, 1071],
          ["Lần", "Thời điểm", "Kênh VHF", "audio_rms", "peak", "clipping_ratio", "Độ trễ (s)", "Ghi chú"],
          [[str(i), "", "", "", "", "", "", ""] for i in range(1, 6)]))

sect = body[-1]
for el in C:
    sect.addprevious(el)

# Word cập nhật Mục lục và số trang khi mở file.
settings = doc.settings.element
if settings.find(qn("w:updateFields")) is None:
    settings.append(parse_xml(f'<w:updateFields {W} w:val="true"/>'))

doc.save(OUT)
print("saved", OUT.name)
