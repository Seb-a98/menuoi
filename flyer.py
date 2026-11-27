"""Build docs/flyer.html: an A4 sheet with two identical A5 flyers (print, then cut in half).

Usage: python flyer.py
"""
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent
DEMO_URL = "https://seb-a98.github.io/menuoi/m/demo-saigon/"
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSfLUP55QpX-TjVeHjC8Oc-bEK1BJ5_rjfIk1kwdWsHPiPDUUw/viewform"
SITE_URL = "seb-a98.github.io/menuoi"


def qr(url: str) -> str:
    return segno.make(url, error="m").svg_inline(scale=4, border=1, dark="#1F1A17")


def flyer(demo_qr: str, form_qr: str) -> str:
    return f"""
<div class="flyer">
  <div class="head"><span class="bubble">Ơi</span><span class="brand">Menu Ơi</span></div>
  <h1>Khách nước ngoài <em>hiểu từng món</em> của quán bạn.</h1>
  <p class="lead">Thực đơn QR <b>Anh · Việt · Hàn · Trung</b>, có giải thích từng món. Khách quét bằng camera, không cần app.</p>
  <div class="vs">
    <div class="bad"><small>Menu dịch thường gặp</small><br>Bún thịt nướng<br><i>“Noodle grilled meat”</i><br><small>→ món gì? có đậu phộng không?</small></div>
    <div class="good"><small>Với Menu Ơi</small><br><b>Grilled Pork &amp; Spring Roll Noodle Bowl</b><br>Cool rice noodles, grilled pork, crispy spring roll, herbs &amp; peanuts…<br><small>Contains: pork, shrimp, peanuts</small></div>
  </div>
  <ul>
    <li>🗣️ Giải thích món, ghi rõ <b>độ cay &amp; dị ứng</b></li>
    <li>🧾 Khách chọn món → <b>màn hình tiếng Việt chữ to</b> đưa cho nhân viên</li>
    <li>⚡ Đổi giá chỉ cần nhắn, cập nhật trong 24 giờ</li>
  </ul>
  <div class="offer">Làm thử <b>MIỄN PHÍ 10 món</b><br><span>Trọn gói 390.000đ · duyệt xong mới trả tiền</span></div>
  <div class="qrs">
    <div>{demo_qr}<p><b>① Xem thực đơn mẫu</b></p></div>
    <div>{form_qr}<p><b>② Đăng ký làm thử</b></p></div>
  </div>
  <p class="foot">{SITE_URL} · Dự án của học sinh TP.HCM, thực hiện cùng phụ huynh</p>
</div>"""


def page() -> str:
    one = flyer(qr(DEMO_URL), qr(FORM_URL))
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Menu Ơi — tờ rơi A5 (in A4, cắt đôi)</title>
<meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
@page{{size:A4 landscape;margin:0}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,"Segoe UI",Roboto,"Noto Sans",sans-serif;color:#1F1A17;background:#ddd}}
.hint{{font:13px system-ui;text-align:center;padding:8px;color:#333}}
.sheet{{width:297mm;height:210mm;margin:0 auto 10mm;background:#fff;display:flex}}
.flyer{{width:148.5mm;height:210mm;padding:10mm 11mm;display:flex;flex-direction:column;gap:4mm;border-right:1px dashed #ccc;background:#FFF8EE}}
.flyer:last-child{{border-right:0}}
.head{{display:flex;align-items:center;gap:2mm}}
.bubble{{background:#C8402A;color:#fff;border-radius:3mm 3mm 3mm 1mm;padding:.5mm 2mm;font-weight:800;font-size:10pt}}
.brand{{font-weight:800;font-size:12pt}}
h1{{font-size:23pt;line-height:1.15;margin:1mm 0 0}} h1 em{{font-style:normal;color:#C8402A}}
.lead{{margin:0;font-size:11.5pt}}
.vs{{display:grid;grid-template-columns:1fr 1.4fr;gap:2mm;font-size:9.5pt;line-height:1.35}}
.vs>div{{border-radius:2.5mm;padding:2mm 2.5mm}}
.bad{{background:#fff;border:1px solid #EADFD2;color:#555}} .good{{background:#F1FAF4;border:1px solid #BFE3CB}}
.vs small{{color:#6B625C;font-size:7pt}}
ul{{margin:0;padding-left:0;list-style:none;font-size:11pt}} li{{margin:1.8mm 0}}
.offer{{background:#C8402A;color:#fff;border-radius:3mm;padding:3mm;text-align:center;font-size:14pt}}
.offer span{{font-size:10.5pt}}
.qrs{{display:flex;justify-content:space-around;text-align:center;margin-top:auto}}
.qrs svg{{width:42mm;height:42mm}} .qrs p{{margin:1mm 0 0;font-size:10.5pt}}
.foot{{text-align:center;font-size:7pt;color:#6B625C;margin:0}}
@media print{{body{{background:none}} .hint{{display:none}} .sheet{{margin:0}}}}
</style></head><body>
<p class="hint">In khổ A4 nằm ngang (Ctrl+P), rồi cắt đôi để được 2 tờ A5. Print A4 landscape, then cut in half.</p>
<div class="sheet">{one}{one}</div>
</body></html>
"""


if __name__ == "__main__":
    out = ROOT / "docs" / "flyer.html"
    out.write_text(page(), encoding="utf-8")
    print("wrote", out.relative_to(ROOT))
