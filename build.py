"""Menu Ơi — static multilingual menu generator.

Usage:
    python build.py                       # build every menu in menus/
    python build.py --base-url https://menuoi.example   # URL encoded in QR codes

Each menus/<slug>.json becomes:
    docs/m/<slug>/index.html   mobile menu (works without JavaScript)
    docs/m/<slug>/qr.svg       QR code pointing at the menu
    docs/m/<slug>/card.html    printable table card
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent
MENUS = ROOT / "menus"
SITE = ROOT / "docs"

LANG_LABEL = {"en": "EN", "vi": "VI", "ko": "한국어", "zh": "中文"}

UI = {
    "menu": {"en": "Menu", "vi": "Thực đơn", "ko": "메뉴", "zh": "菜单"},
    "popular": {"en": "Popular", "vi": "Nên thử", "ko": "인기", "zh": "招牌"},
    "spicy": {"en": "Spicy", "vi": "Cay", "ko": "매운맛", "zh": "辣"},
    "veg": {"en": "Vegetarian", "vi": "Món chay", "ko": "채식", "zh": "素食"},
    "contains": {"en": "Contains", "vi": "Có chứa", "ko": "포함", "zh": "含有"},
    "add": {"en": "Add", "vi": "Thêm", "ko": "담기", "zh": "添加"},
    "my_order": {"en": "My order", "vi": "Món đã chọn", "ko": "내 주문", "zh": "我的点单"},
    "show_staff": {
        "en": "Show this screen to the staff",
        "vi": "Đưa màn hình này cho nhân viên",
        "ko": "직원에게 이 화면을 보여주세요",
        "zh": "请把这个画面给服务员看",
    },
    "empty": {
        "en": "Tap “Add” on any dish to build a list you can show to the staff.",
        "vi": "Bấm “Thêm” ở món bạn muốn để tạo danh sách gọi món.",
        "ko": "메뉴의 ‘담기’를 눌러 직원에게 보여줄 주문 목록을 만드세요.",
        "zh": "点击菜品上的“添加”，生成可以给服务员看的点单列表。",
    },
    "requests": {"en": "Requests", "vi": "Yêu cầu", "ko": "요청 사항", "zh": "特别要求"},
    "total": {"en": "Estimated total", "vi": "Tạm tính", "ko": "예상 합계", "zh": "预计合计"},
    "clear": {"en": "Clear", "vi": "Xóa hết", "ko": "비우기", "zh": "清空"},
    "close": {"en": "Back to menu", "vi": "Quay lại", "ko": "메뉴로", "zh": "返回菜单"},
    "prices": {
        "en": "Prices in Vietnamese đồng (VND). USD amounts are approximate.",
        "vi": "Giá tính bằng VNĐ.",
        "ko": "가격은 베트남 동(VND) 기준이며 USD는 대략적인 금액입니다.",
        "zh": "价格以越南盾（VND）计，美元金额仅供参考。",
    },
    "ai_note": {
        "en": "Some translations are AI-assisted. Staff can confirm any detail.",
        "vi": "Một số bản dịch có hỗ trợ của AI.",
        "ko": "일부 번역은 AI의 도움을 받았습니다. 궁금한 점은 직원에게 확인해 주세요.",
        "zh": "部分翻译由AI辅助完成，如有疑问请向服务员确认。",
    },
    "staff_header": {"en": "Order", "vi": "Khách gọi món", "ko": "주문", "zh": "点单"},
    "demo": {
        "en": "DEMO — fictional restaurant, for illustration only",
        "vi": "BẢN DEMO — quán ăn giả định, chỉ để minh họa",
        "ko": "데모 — 설명을 위한 가상의 식당입니다",
        "zh": "演示 — 虚构餐厅，仅作示例",
    },
    "trial": {
        "en": "FREE PREVIEW by Menu Ơi — first dishes only",
        "vi": "BẢN THỬ MIỄN PHÍ của Menu Ơi — chỉ gồm vài món đầu",
        "ko": "Menu Ơi 무료 미리보기 — 일부 메뉴만 표시",
        "zh": "Menu Ơi 免费预览 — 仅展示部分菜品",
    },
    "scan_full": {
        "en": "Scan for the full menu in English · 한국어 · 中文",
        "vi": "Quét mã để xem thực đơn đầy đủ 4 ngôn ngữ",
        "ko": "전체 메뉴(한국어)는 QR을 스캔하세요",
        "zh": "扫码查看中文完整菜单",
    },
    "scan": {
        "en": "Scan for the menu — no app needed",
        "vi": "Quét mã để xem thực đơn",
        "ko": "카메라로 스캔하면 메뉴가 열려요 (앱 불필요)",
        "zh": "扫码查看菜单，无需下载App",
    },
}

TAGS = {
    "peanut": {"en": "peanuts", "vi": "đậu phộng", "ko": "땅콩", "zh": "花生"},
    "shellfish": {"en": "shellfish/shrimp", "vi": "tôm, cua", "ko": "갑각류(새우)", "zh": "虾蟹类"},
    "fish": {"en": "fish sauce", "vi": "nước mắm", "ko": "피시소스", "zh": "鱼露"},
    "egg": {"en": "egg", "vi": "trứng", "ko": "달걀", "zh": "鸡蛋"},
    "gluten": {"en": "wheat (gluten)", "vi": "lúa mì", "ko": "밀(글루텐)", "zh": "小麦（麸质）"},
    "dairy": {"en": "milk", "vi": "sữa", "ko": "우유", "zh": "奶"},
    "soy": {"en": "soy", "vi": "đậu nành", "ko": "대두", "zh": "大豆"},
    "pork": {"en": "pork", "vi": "thịt heo", "ko": "돼지고기", "zh": "猪肉"},
    "beef": {"en": "beef", "vi": "thịt bò", "ko": "소고기", "zh": "牛肉"},
    "chicken": {"en": "chicken", "vi": "thịt gà", "ko": "닭고기", "zh": "鸡肉"},
}

REQUESTS = [
    {"vi": "Không cay", "en": "No chili", "ko": "안 맵게", "zh": "不要辣"},
    {"vi": "Ít cay", "en": "Less spicy", "ko": "덜 맵게", "zh": "少辣"},
    {"vi": "Không rau mùi (ngò)", "en": "No cilantro", "ko": "고수 빼주세요", "zh": "不要香菜"},
    {"vi": "Không đậu phộng – dị ứng", "en": "No peanuts – allergy", "ko": "땅콩 빼주세요 (알레르기)", "zh": "不要花生（过敏）"},
    {"vi": "Không đá", "en": "No ice", "ko": "얼음 빼주세요", "zh": "不加冰"},
    {"vi": "Ít đường", "en": "Less sugar", "ko": "설탕 적게", "zh": "少糖"},
]

e = html.escape


def t(d: dict, langs: list[str], tag: str = "span") -> str:
    """Render one string per language; CSS shows only the active one."""
    out = []
    for lg in langs:
        val = d.get(lg) or d.get("en") or ""
        out.append(f'<{tag} class="l-{lg}" lang="{lg}">{e(val)}</{tag}>')
    return "".join(out)


def vnd(n: int) -> str:
    return f"{n:,}".replace(",", ".") + "₫"


def usd(n: int, rate: float | None) -> str:
    if not rate:
        return ""
    return f"≈ ${n / rate:.2f}"


def item_text(item: dict, field: str, lg: str) -> str:
    if lg == "vi":
        return item["vi_name"] if field == "name" else item.get("desc", {}).get("vi", "")
    return item.get(field, {}).get(lg, "")


def render_item(item: dict, langs: list[str], rate) -> str:
    names = {lg: item_text(item, "name", lg) for lg in langs}
    descs = {lg: item_text(item, "desc", lg) for lg in langs}
    badges = []
    if item.get("popular"):
        badges.append(f'<span class="badge pop">★ {t(UI["popular"], langs)}</span>')
    if item.get("spice"):
        badges.append(f'<span class="badge hot" title="spice level {item["spice"]}/3">{"🌶" * item["spice"]} {t(UI["spicy"], langs)}</span>')
    if item.get("veg"):
        badges.append(f'<span class="badge veg">🌱 {t(UI["veg"], langs)}</span>')
    contains = ""
    tags = [tg for tg in item.get("contains", []) if tg in TAGS]
    if tags:
        per_lang = {lg: ", ".join(TAGS[tg][lg] for tg in tags) for lg in langs}
        contains = f'<p class="contains"><b>{t(UI["contains"], langs)}:</b> {t(per_lang, langs)}</p>'
    return f"""
<article class="dish" id="{e(item['id'])}">
  <div class="dish-main">
    <h3>{t(names, langs)}</h3>
    <p class="vi-name not-vi" lang="vi">{e(item['vi_name'])}</p>
    <p class="desc">{t(descs, langs)}</p>
    <div class="badges">{''.join(badges)}</div>
    {contains}
  </div>
  <div class="dish-side">
    <p class="price">{vnd(item['price'])}</p>
    <p class="usd not-vi">{usd(item['price'], rate)}</p>
    <button class="add" type="button" data-id="{e(item['id'])}">+ {t(UI['add'], langs)}</button>
  </div>
</article>"""


def render_menu(menu: dict, menu_url: str) -> str:
    langs = menu["languages"]
    default = langs[0]
    rate = menu.get("usd_rate")
    name = menu["name"]
    title = f"{name.get('en', name['vi'])} — {UI['menu']['en']}"

    nav, sections, items_js = [], [], {}
    for cat in menu["categories"]:
        nav.append(f'<a href="#cat-{e(cat["id"])}">{t(cat["name"], langs)}</a>')
        dishes = "".join(render_item(it, langs, rate) for it in cat["items"])
        sections.append(f'<section id="cat-{e(cat["id"])}"><h2>{t(cat["name"], langs)}</h2>{dishes}</section>')
        for it in cat["items"]:
            items_js[it["id"]] = {
                "vi": it["vi_name"],
                "price": it["price"],
                "name": {lg: item_text(it, "name", lg) for lg in langs},
            }

    demo = ""
    if menu.get("is_demo"):
        demo = f'<div class="demo-banner">{t(UI["demo"], langs)}</div>'
    elif menu.get("is_trial"):
        demo = f'<div class="demo-banner trial">{t(UI["trial"], langs)}</div>'
    robots = '<meta name="robots" content="noindex">' if (menu.get("is_demo") or menu.get("is_trial")) else ""
    lang_buttons = "".join(
        f'<button type="button" class="lang" data-lang="{lg}" aria-pressed="{str(lg == default).lower()}">{LANG_LABEL[lg]}</button>'
        for lg in langs
    )
    requests_html = "".join(
        f'<label class="req"><input type="checkbox" data-vi="{e(r["vi"])}"> <span class="req-vi">{e(r["vi"])}</span>'
        f'<span class="not-vi"> · {t(r, [lg for lg in langs if lg != "vi"])}</span></label>'
        for r in REQUESTS
    )
    hide_css = "\n".join(f"html.{lg} .l-{lg}{{display:inline}}" for lg in langs)
    data = json.dumps(
        {"slug": menu["slug"], "rate": rate, "items": items_js, "ui": {k: UI[k] for k in ("add",)}},
        ensure_ascii=False,
    ).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="{default}" class="{default}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(menu.get('tagline', {}).get('en', ''))}">
<meta name="theme-color" content="#C8402A">
{robots}
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%23C8402A'/%3E%3Ctext x='32' y='43' font-size='30' text-anchor='middle' fill='white' font-family='sans-serif' font-weight='700'%3E%C6%A0i%3C/text%3E%3C/svg%3E">
<style>
:root{{--chili:#C8402A;--herb:#2F7D4F;--rice:#FFF8EE;--ink:#1F1A17;--muted:#6B625C;--line:#EADFD2;--card:#fff}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","Noto Sans KR","Noto Sans SC",sans-serif;background:var(--rice);color:var(--ink);line-height:1.45}}
[class^="l-"],[class*=" l-"]{{display:none}}
{hide_css}
html.vi .not-vi{{display:none}}
.demo-banner{{background:#3A2F28;color:#FFE9C7;text-align:center;font-size:.8rem;padding:.4rem;letter-spacing:.02em}}
.demo-banner.trial{{background:var(--herb);color:#fff}}
header{{padding:1.1rem 1rem .6rem;max-width:720px;margin:auto}}
.brandline{{display:flex;justify-content:space-between;align-items:flex-start;gap:.5rem}}
h1{{font-size:1.5rem;margin:0}}
.sub{{color:var(--muted);margin:.2rem 0 0;font-size:.9rem}}
.langs{{display:flex;gap:.3rem;flex-wrap:wrap;justify-content:flex-end}}
.lang{{border:1px solid var(--line);background:#fff;border-radius:999px;padding:.35rem .7rem;font:inherit;font-size:.85rem;cursor:pointer}}
.lang[aria-pressed="true"]{{background:var(--chili);color:#fff;border-color:var(--chili)}}
nav{{position:sticky;top:0;background:rgba(255,248,238,.96);backdrop-filter:blur(6px);border-bottom:1px solid var(--line);z-index:5}}
nav .inner{{max-width:720px;margin:auto;display:flex;gap:.4rem;overflow-x:auto;padding:.55rem 1rem;scrollbar-width:none}}
nav .inner::-webkit-scrollbar{{display:none}}
nav a{{white-space:nowrap;text-decoration:none;color:var(--ink);background:#fff;border:1px solid var(--line);padding:.3rem .75rem;border-radius:999px;font-size:.9rem}}
main{{max-width:720px;margin:auto;padding:0 1rem 7rem}}
h2{{font-size:1.1rem;margin:1.4rem 0 .6rem;color:var(--chili)}}
section{{scroll-margin-top:3.5rem}}
.dish{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:.85rem;margin-bottom:.65rem;display:flex;gap:.75rem;justify-content:space-between}}
.dish h3{{font-size:1.02rem;margin:0}}
.vi-name{{margin:.1rem 0 0;color:var(--muted);font-size:.88rem;font-style:italic}}
.desc{{margin:.35rem 0 .4rem;font-size:.92rem}}
.badges{{display:flex;flex-wrap:wrap;gap:.3rem}}
.badge{{font-size:.75rem;border-radius:6px;padding:.1rem .45rem;background:#F4EDE4}}
.badge.pop{{background:#FFF0C2}} .badge.hot{{background:#FDE2DC}} .badge.veg{{background:#DDF1E3;color:#1D5A36}}
.contains{{font-size:.8rem;color:var(--muted);margin:.4rem 0 0}}
.dish-side{{text-align:right;min-width:5.6rem;display:flex;flex-direction:column;align-items:flex-end}}
.price{{font-weight:700;margin:0}} .usd{{margin:0;color:var(--muted);font-size:.8rem}}
.add{{margin-top:auto;border:0;background:var(--herb);color:#fff;border-radius:10px;padding:.45rem .7rem;font:inherit;font-size:.85rem;cursor:pointer}}
.add.added{{background:#1D5A36}}
footer{{color:var(--muted);font-size:.8rem;text-align:center;padding:1rem;max-width:720px;margin:auto}}
footer a{{color:inherit}}
.bar{{position:fixed;left:0;right:0;bottom:0;padding:.7rem 1rem calc(.7rem + env(safe-area-inset-bottom));background:linear-gradient(transparent,var(--rice) 30%);display:none;z-index:9}}
.bar.show{{display:block}}
.bar button{{width:100%;max-width:688px;display:block;margin:auto;border:0;border-radius:14px;background:var(--chili);color:#fff;font:inherit;font-weight:700;padding:.9rem;font-size:1rem;cursor:pointer;box-shadow:0 6px 20px rgba(200,64,42,.3)}}
.sheet{{position:fixed;inset:0;background:var(--rice);z-index:20;overflow:auto;display:none}}
.sheet.open{{display:block}}
.sheet .inner{{max-width:720px;margin:auto;padding:1rem 1rem 3rem}}
.staff{{background:#fff;border:2px solid var(--ink);border-radius:16px;padding:1rem;margin:.6rem 0}}
.staff h2{{color:var(--ink);margin:0 0 .2rem;font-size:1.3rem}}
.staff .hint{{color:var(--muted);margin:0 0 .6rem;font-size:.85rem}}
.line{{display:flex;align-items:center;gap:.5rem;padding:.55rem 0;border-bottom:1px dashed var(--line)}}
.line .q{{font-size:1.5rem;font-weight:800;min-width:2.6rem}}
.line .n{{flex:1}} .line .n b{{font-size:1.25rem;display:block}} .line .n small{{color:var(--muted)}}
.qty{{display:flex;gap:.25rem}} .qty button{{width:2.2rem;height:2.2rem;border-radius:50%;border:1px solid var(--line);background:#fff;font-size:1.1rem;cursor:pointer}}
.req{{display:block;padding:.4rem 0;font-size:1rem}} .req-vi{{font-weight:700}}
.chosen-req{{font-size:1.2rem;font-weight:700;margin:.6rem 0 0}}
.total{{text-align:right;font-weight:700;margin:.8rem 0 0}}
.row{{display:flex;gap:.5rem;margin-top:1rem}}
.row button{{flex:1;padding:.8rem;border-radius:12px;font:inherit;cursor:pointer;border:1px solid var(--line);background:#fff}}
.row .primary{{background:var(--ink);color:#fff;border-color:var(--ink)}}
.muted{{color:var(--muted)}}
@media print{{nav,.bar,.lang,.add{{display:none!important}}}}
</style>
</head>
<body>
{demo}
<header>
  <div class="brandline">
    <div>
      <h1>{t({lg: name.get(lg, name['vi']) for lg in langs}, langs)}</h1>
      <p class="sub">{t(menu.get('tagline', {}), langs)}</p>
      <p class="sub">{e(menu.get('address', ''))}{' · ' + e(menu['hours']) if menu.get('hours') else ''}</p>
    </div>
    <div class="langs" role="group" aria-label="Language">{lang_buttons}</div>
  </div>
</header>
<nav><div class="inner">{''.join(nav)}</div></nav>
<main>
{''.join(sections)}
<p class="muted" style="font-size:.85rem;margin-top:1.2rem">{t(UI['prices'], langs)} {t(UI['ai_note'], langs)}</p>
</main>
<footer>Menu Ơi · {e(menu_url)}</footer>

<div class="bar" id="bar"><button type="button" id="open">🧾 {t(UI['my_order'], langs)} (<span id="count">0</span>)</button></div>

<div class="sheet" id="sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
  <div class="inner">
    <h2 id="sheet-title" style="color:var(--chili)">{t(UI['show_staff'], langs)}</h2>
    <div class="staff">
      <h2 lang="vi">{e(UI['staff_header']['vi'])}:</h2>
      <p class="hint not-vi">{t({k: v for k, v in UI['staff_header'].items() if k != 'vi'}, [lg for lg in langs if lg != 'vi'])}</p>
      <div id="lines"></div>
      <p class="chosen-req" id="chosen-req" lang="vi"></p>
      <p class="total"><span>{t(UI['total'], langs)}:</span> <span id="total">0₫</span></p>
    </div>
    <p class="muted" id="empty">{t(UI['empty'], langs)}</p>
    <h3>{t(UI['requests'], langs)}</h3>
    <div id="reqs">{requests_html}</div>
    <div class="row">
      <button type="button" id="clear">{t(UI['clear'], langs)}</button>
      <button type="button" class="primary" id="close">{t(UI['close'], langs)}</button>
    </div>
  </div>
</div>

<script id="menu-data" type="application/json">{data}</script>
<script>
(function(){{
  var D = JSON.parse(document.getElementById('menu-data').textContent);
  var root = document.documentElement, KEY = 'menuoi:' + D.slug;
  var state = {{lang: null, order: {{}}, req: []}};
  try {{ Object.assign(state, JSON.parse(localStorage.getItem(KEY) || '{{}}')); }} catch (_) {{}}
  function save(){{ try {{ localStorage.setItem(KEY, JSON.stringify(state)); }} catch (_) {{}} }}
  function fmt(n){{ return n.toLocaleString('vi-VN') + '₫'; }}
  function setLang(lg){{
    root.className = lg; root.lang = lg; state.lang = lg; save();
    document.querySelectorAll('.lang').forEach(function(b){{ b.setAttribute('aria-pressed', String(b.dataset.lang === lg)); }});
  }}
  if (!state.lang) {{
    var nav = (navigator.language || 'en').slice(0, 2);
    state.lang = document.querySelector('.lang[data-lang="' + nav + '"]') ? nav : root.className;
  }}
  setLang(state.lang);
  document.querySelectorAll('.lang').forEach(function(b){{ b.onclick = function(){{ setLang(b.dataset.lang); render(); }}; }});

  var sheet = document.getElementById('sheet');
  function render(){{
    var lines = document.getElementById('lines'), html = '', count = 0, total = 0;
    Object.keys(state.order).forEach(function(id){{
      var q = state.order[id], it = D.items[id]; if (!it || q < 1) return;
      count += q; total += q * it.price;
      var other = state.lang === 'vi' ? '' : '<small>' + (it.name[state.lang] || '') + '</small>';
      html += '<div class="line"><span class="q">' + q + '×</span><span class="n"><b lang="vi">' + it.vi + '</b>' + other +
        '</span><span class="qty"><button type="button" aria-label="−" data-d="-1" data-id="' + id + '">−</button>' +
        '<button type="button" aria-label="+" data-d="1" data-id="' + id + '">+</button></span></div>';
    }});
    lines.innerHTML = html;
    document.getElementById('count').textContent = count;
    document.getElementById('total').textContent = fmt(total);
    document.getElementById('empty').style.display = count ? 'none' : 'block';
    document.getElementById('bar').classList.toggle('show', count > 0 && !sheet.classList.contains('open'));
    document.getElementById('chosen-req').textContent = state.req.join(' · ');
    document.querySelectorAll('#reqs input').forEach(function(c){{ c.checked = state.req.indexOf(c.dataset.vi) > -1; }});
    document.querySelectorAll('.add').forEach(function(b){{ b.classList.toggle('added', !!state.order[b.dataset.id]); }});
  }}
  function bump(id, d){{
    state.order[id] = Math.max(0, (state.order[id] || 0) + d);
    if (!state.order[id]) delete state.order[id];
    save(); render();
  }}
  document.querySelectorAll('.add').forEach(function(b){{ b.onclick = function(){{ bump(b.dataset.id, 1); }}; }});
  document.getElementById('lines').onclick = function(ev){{
    var b = ev.target.closest('button'); if (b) bump(b.dataset.id, Number(b.dataset.d));
  }};
  document.querySelectorAll('#reqs input').forEach(function(c){{
    c.onchange = function(){{
      state.req = state.req.filter(function(r){{ return r !== c.dataset.vi; }});
      if (c.checked) state.req.push(c.dataset.vi);
      save(); render();
    }};
  }});
  document.getElementById('open').onclick = function(){{ sheet.classList.add('open'); window.scrollTo(0, 0); render(); }};
  document.getElementById('close').onclick = function(){{ sheet.classList.remove('open'); render(); }};
  document.getElementById('clear').onclick = function(){{ state.order = {{}}; state.req = []; save(); render(); }};
  render();
}})();
</script>
</body>
</html>
"""


def render_card(menu: dict, qr_svg: str, menu_url: str) -> str:
    langs = menu["languages"]
    name = menu["name"]
    scan_lines = "".join(f'<p lang="{lg}">{e(UI["scan"][lg])}</p>' for lg in langs)
    labels = " · ".join(e(UI["menu"][lg]) for lg in langs)
    demo = f'<p class="demo">{e(UI["demo"]["en"])}</p>' if menu.get("is_demo") else ""
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>QR card — {e(name['vi'])}</title>
<style>
@page{{size:A6;margin:0}}
body{{margin:0;font-family:system-ui,"Segoe UI",Roboto,"Noto Sans","Noto Sans KR","Noto Sans SC",sans-serif;background:#eee}}
.card{{width:105mm;height:148mm;margin:10mm auto;background:#FFF8EE;border-radius:4mm;padding:8mm;box-sizing:border-box;text-align:center;display:flex;flex-direction:column;justify-content:space-between;border-top:6mm solid #C8402A}}
h1{{margin:0;font-size:15pt}} .labels{{font-size:12pt;font-weight:700;color:#C8402A;margin:2mm 0}}
.qr svg{{width:62mm;height:62mm}} p{{margin:.8mm 0;font-size:8.5pt}} .brand{{font-size:7.5pt;color:#6B625C}}
.demo{{font-size:7pt;color:#6B625C;font-style:italic}}
@media print{{body{{background:none}} .card{{margin:0}}}}
</style></head><body>
<div class="card">
  <div><h1>{e(name['vi'])}</h1><div class="labels">{labels}</div></div>
  <div class="qr">{qr_svg}</div>
  <div>{scan_lines}{demo}<p class="brand">Menu Ơi · {e(menu_url)}</p></div>
</div>
</body></html>
"""


def render_print(menu: dict, qr_svg: str, menu_url: str) -> str:
    """A4 printable menu (open in browser → Print → Save as PDF)."""
    langs = menu["languages"]
    extra = [lg for lg in langs if lg not in ("vi", "en")]
    name = menu["name"]
    cats = []
    for cat in menu["categories"]:
        rows = []
        for it in cat["items"]:
            marks = ("🌶" * it.get("spice", 0)) + (" 🌱" if it.get("veg") else "") + (" ★" if it.get("popular") else "")
            tags = [TAGS[tg]["en"] for tg in it.get("contains", []) if tg in TAGS]
            others = " · ".join(e(it["name"][lg]) for lg in extra if it.get("name", {}).get(lg))
            rows.append(f"""
<div class="it">
  <div class="top"><b>{e(it['vi_name'])}</b><span class="dots"></span><b>{vnd(it['price'])}</b></div>
  <div class="en">{e(it['name'].get('en', ''))} <span class="mk">{marks}</span></div>
  <div class="ds">{e(it.get('desc', {}).get('en', ''))}{(' <i>Contains: ' + e(', '.join(tags)) + '</i>') if tags else ''}</div>
  {f'<div class="ot">{others}</div>' if others else ''}
</div>""")
        cat_title = " · ".join(e(cat["name"][lg]) for lg in ("vi", "en") if cat["name"].get(lg))
        cats.append(f'<section><h2>{cat_title}</h2>{"".join(rows)}</section>')
    banner = ""
    if menu.get("is_demo"):
        banner = f'<p class="note">{e(UI["demo"]["en"])}</p>'
    elif menu.get("is_trial"):
        banner = f'<p class="note">{e(UI["trial"]["en"])}</p>'
    scan = "Quét mã · Scan · " + " · ".join(LANG_LABEL[lg] for lg in langs)
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Print menu — {e(name['vi'])}</title>
<meta name="robots" content="noindex">
<style>
@page{{size:A4;margin:12mm}}
body{{margin:0;font-family:system-ui,"Segoe UI",Roboto,"Noto Sans","Noto Sans KR","Noto Sans SC",sans-serif;color:#1F1A17;background:#eee}}
.page{{max-width:210mm;margin:8mm auto;background:#fff;padding:12mm;box-sizing:border-box}}
header{{display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #C8402A;padding-bottom:4mm;margin-bottom:4mm}}
h1{{margin:0;font-size:20pt}} .sub{{margin:1mm 0 0;color:#6B625C;font-size:10pt}}
.qr{{text-align:center;font-size:7pt;color:#6B625C;max-width:42mm}} .qr svg{{width:30mm;height:30mm}}
.cols{{columns:2;column-gap:8mm}}
section{{break-inside:avoid-column;margin-bottom:4mm}}
h2{{font-size:11pt;color:#C8402A;margin:0 0 2mm;text-transform:uppercase;letter-spacing:.04em}}
.it{{break-inside:avoid;margin-bottom:2.6mm}}
.top{{display:flex;gap:2mm;font-size:10.5pt}} .dots{{flex:1;border-bottom:1px dotted #bbb;margin-bottom:1.2mm}}
.en{{font-size:9.5pt;font-weight:600}} .mk{{font-weight:400}}
.ds{{font-size:8pt;color:#3d3530;line-height:1.3}} .ds i{{color:#6B625C}}
.ot{{font-size:8pt;color:#6B625C}}
.note{{background:#F4EDE4;padding:2mm 3mm;font-size:8pt;margin:0 0 3mm}}
footer{{margin-top:3mm;font-size:7.5pt;color:#6B625C;text-align:center}}
.hint{{max-width:210mm;margin:6mm auto 0;font:13px system-ui;color:#444}}
@media print{{body{{background:none}} .page{{margin:0;padding:0}} .hint{{display:none}}}}
</style></head><body>
<p class="hint">Bấm Ctrl+P → “Lưu dưới dạng PDF” để lưu thực đơn in. (Print → Save as PDF)</p>
<div class="page">
<header>
  <div><h1>{e(name['vi'])}</h1><p class="sub">{e(name.get('en', ''))}{' · ' + e(menu['address']) if menu.get('address') else ''}</p></div>
  <div class="qr">{qr_svg}<div>{scan}</div></div>
</header>
{banner}
<div class="cols">{''.join(cats)}</div>
<footer>🌶 spicy · 🌱 vegetarian · ★ popular · Prices in VND · Menu Ơi · {e(menu_url)}</footer>
</div>
</body></html>
"""


def build(base_url: str, only: str | None = None) -> list[Path]:
    built = []
    for path in sorted(MENUS.glob("*.json")):
        if path.name.startswith("_"):
            continue
        menu = json.loads(path.read_text(encoding="utf-8"))
        if only and menu.get("slug") != only:
            continue
        validate(menu, path.name)
        out = SITE / "m" / menu["slug"]
        out.mkdir(parents=True, exist_ok=True)
        url = f"{base_url.rstrip('/')}/m/{menu['slug']}/"
        (out / "index.html").write_text(render_menu(menu, url), encoding="utf-8")
        qr = segno.make(url, error="m")
        qr.save(str(out / "qr.svg"), scale=8, border=2, dark="#1F1A17")
        svg_inline = qr.svg_inline(scale=8, border=2, dark="#1F1A17")
        (out / "card.html").write_text(render_card(menu, svg_inline, url), encoding="utf-8")
        small_qr = qr.svg_inline(scale=4, border=1, dark="#1F1A17")
        (out / "print.html").write_text(render_print(menu, small_qr, url), encoding="utf-8")
        built.append(out)
        print(f"built {menu['slug']}: {sum(len(c['items']) for c in menu['categories'])} dishes -> {out.relative_to(ROOT)}")
    return built


def validate(menu: dict, fname: str) -> None:
    problems = []
    for key in ("slug", "name", "languages", "categories"):
        if key not in menu:
            problems.append(f"missing '{key}'")
    langs = menu.get("languages", [])
    ids = set()
    for cat in menu.get("categories", []):
        for it in cat.get("items", []):
            if it["id"] in ids:
                problems.append(f"duplicate id {it['id']}")
            ids.add(it["id"])
            for lg in langs:
                if lg != "vi" and not it.get("name", {}).get(lg):
                    problems.append(f"{it['id']}: missing {lg} name")
                if not item_text(it, "desc", lg):
                    problems.append(f"{it['id']}: missing {lg} description")
            for tg in it.get("contains", []):
                if tg not in TAGS:
                    problems.append(f"{it['id']}: unknown tag '{tg}'")
    n_items = sum(len(c.get("items", [])) for c in menu.get("categories", []))
    if menu.get("is_trial") and n_items > 10:
        problems.append(f"trial menus are limited to 10 dishes (has {n_items})")
    if menu.get("is_demo") and menu.get("is_trial"):
        problems.append("choose is_demo OR is_trial, not both")
    if problems:
        sys.exit(f"{fname}:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8765")
    ap.add_argument("--only", help="build just this slug")
    args = ap.parse_args()
    build(args.base_url, args.only)
