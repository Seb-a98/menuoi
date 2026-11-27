"""Menu Ơi — order + VietQR payment helper (runs fully offline).

The VietQR code is generated locally (NAPAS/EMVCo format) so bank details are
never sent to a third-party website.

Setup (once, with the account holder / guardian):
    copy config.example.json to config.local.json and fill in the bank details.
    config.local.json and private/ are git-ignored and must never be published.

Usage:
    python order.py selftest
    python order.py new --customer "Quan Co Ba" --plan starter [--amount 390000]
    python order.py paid MO-1127-01        # after you SEE the money in the bank app
    python order.py list
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
import unicodedata
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / "private"
ORDERS = PRIVATE / "orders.csv"
CONFIG = ROOT / "config.local.json"

PLANS = {"starter": 390000, "care": 79000, "maps": 200000}
FIELDS = ["order_id", "created", "customer", "plan", "amount_vnd", "status", "paid_at", "note"]

# Common bank BINs (NAPAS). Verify yours in your bank app before use.
BANK_BINS = {
    "Vietcombank": "970436", "VietinBank": "970415", "BIDV": "970418", "Agribank": "970405",
    "Techcombank": "970407", "MB": "970422", "ACB": "970416", "VPBank": "970432",
    "TPBank": "970423", "Sacombank": "970403", "VIB": "970441", "HDBank": "970437",
}


def crc16_ccitt(data: str) -> int:
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def tlv(tag: str, value: str) -> str:
    if len(value) > 99:
        raise ValueError(f"field {tag} too long")
    return f"{tag}{len(value):02d}{value}"


def ascii_memo(text: str, limit: int = 25) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    clean = "".join(c for c in text.upper() if c.isalnum() or c == " ")
    return " ".join(clean.split())[:limit]


def vietqr_payload(bank_bin: str, account: str, amount: int, memo: str) -> str:
    beneficiary = tlv("00", bank_bin) + tlv("01", account)
    merchant = tlv("00", "A000000727") + tlv("01", beneficiary) + tlv("02", "QRIBFTTA")
    body = (
        tlv("00", "01")
        + tlv("01", "12")  # dynamic QR: amount is fixed
        + tlv("38", merchant)
        + tlv("53", "704")  # VND
        + tlv("54", str(int(amount)))
        + tlv("58", "VN")
        + tlv("62", tlv("08", ascii_memo(memo)))
        + "6304"
    )
    return body + f"{crc16_ccitt(body):04X}"


def load_orders() -> list[dict]:
    if not ORDERS.exists():
        return []
    with ORDERS.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save_orders(rows: list[dict]) -> None:
    PRIVATE.mkdir(exist_ok=True)
    with ORDERS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def load_config() -> dict:
    if not CONFIG.exists():
        sys.exit("config.local.json not found. Copy config.example.json and fill it in with the account holder.")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    for k in ("bank_bin", "account_number", "account_name"):
        if not cfg.get(k) or "FILL" in str(cfg[k]):
            sys.exit(f"config.local.json: '{k}' is not filled in yet.")
    return cfg


def cmd_new(a) -> None:
    cfg = load_config()
    amount = a.amount or PLANS[a.plan]
    rows = load_orders()
    today = dt.date.today().strftime("%m%d")
    n = sum(1 for r in rows if r["order_id"].startswith(f"MO-{today}")) + 1
    oid = f"MO-{today}-{n:02d}"
    rows.append({"order_id": oid, "created": dt.datetime.now().isoformat(timespec="minutes"),
                 "customer": a.customer, "plan": a.plan, "amount_vnd": amount,
                 "status": "awaiting_payment", "paid_at": "", "note": a.note or ""})
    save_orders(rows)
    memo = f"{oid.replace('-', '')} MENUOI"
    payload = vietqr_payload(cfg["bank_bin"], cfg["account_number"], amount, memo)
    qdir = PRIVATE / "qr"
    qdir.mkdir(parents=True, exist_ok=True)
    out = qdir / f"{oid}.png"
    segno.make(payload, error="m").save(str(out), scale=10, border=3)
    print(f"Order {oid}: {a.customer} · {a.plan} · {amount:,} VND".replace(",", "."))
    print(f"Transfer memo: {ascii_memo(memo)}")
    print(f"QR image (send to customer only): {out}")
    print("Mark as paid ONLY after the money shows in the bank app:  python order.py paid", oid)


def cmd_paid(a) -> None:
    rows = load_orders()
    for r in rows:
        if r["order_id"] == a.order_id:
            r["status"] = "paid"
            r["paid_at"] = dt.datetime.now().isoformat(timespec="minutes")
            save_orders(rows)
            print(f"{a.order_id} marked paid ({r['amount_vnd']} VND). Remember to add it to business/finances.md.")
            return
    sys.exit(f"order {a.order_id} not found")


def cmd_list(_a) -> None:
    rows = load_orders()
    if not rows:
        print("no orders yet")
    paid = 0
    for r in rows:
        print(f"{r['order_id']}  {r['status']:<17} {int(r['amount_vnd']):>9,}  {r['customer']}".replace(",", "."))
        if r["status"] == "paid":
            paid += int(r["amount_vnd"])
    print(f"verified revenue: {paid:,} VND".replace(",", "."))


def cmd_selftest(_a) -> None:
    assert crc16_ccitt("123456789") == 0x29B1, "CRC check failed"
    assert ascii_memo("Quán Cô Ba – Đơn 1") == "QUAN CO BA DON 1"
    p = vietqr_payload("970436", "0123456789", 390000, "MO112701 MENUOI")
    assert p.startswith("000201010212") and "5303704" in p and "5406390000" in p and "5802VN" in p
    assert p[-8:-4] == "6304" and p[-4:] == f"{crc16_ccitt(p[:-4]):04X}"
    print("selftest ok")
    print("sample payload (fake account):", p)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("--customer", required=True)
    n.add_argument("--plan", choices=PLANS, default="starter")
    n.add_argument("--amount", type=int)
    n.add_argument("--note")
    n.set_defaults(fn=cmd_new)
    p = sub.add_parser("paid")
    p.add_argument("order_id")
    p.set_defaults(fn=cmd_paid)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
