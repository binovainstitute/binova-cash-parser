#!/usr/bin/env python3
"""
Binova Rekening Koran & Cash Parser (Deterministic Python Engine v1.1.0)
Open-source Indonesian bank & e-wallet statement parser (24+ banks/e-wallets).
Zero external dependencies required for CSV/TSV/TXT parsing, audit, and analytics.
License: Apache-2.0 (Binova Institute / PT Inovasi Berdampak Besar)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CATEGORIES = {
    "OP_IN": {"label": "Kas Masuk Operasional", "short": "Op. Masuk"},
    "OP_OUT_COGS": {"label": "HPP & Supplier", "short": "HPP/Supplier"},
    "OP_OUT_FIXED": {"label": "Fixed OpEx (Gaji/Sewa/Pajak)", "short": "Fixed OpEx"},
    "FIN_INV": {"label": "Utang, CapEx & Prive", "short": "Utang/CapEx/Prive"},
    "INTERNAL": {"label": "Pindah Buku (Netral)", "short": "Pindah Buku"},
}

CAT_RULES = [
    ("INTERNAL", re.compile(r"(pindah\s*buku|overbook|antar\s*rek|internal\s*trf|switching\s*sendiri|setor\s*antar|top\s*up\s*rek\s*sendiri)", re.I)),
    ("FIN_INV", re.compile(r"(prive|tarik\s*pemilik|pribadi|owner\s*draw|dividen|cicilan|angsuran|leasing|kredit\s*inv|pinjaman|biaya\s*adm|bunga\s*pinjaman|provisi|pajak\s*bunga|capex|beli\s*mesin|renovasi|aset\s*tetap)", re.I)),
    ("OP_OUT_FIXED", re.compile(r"(gaji|payroll|thr|bpjs|pph|ppn|pajak\s*negara|djp|sewa\s*kantor|sewa\s*gerai|sewa\s*ruko|listrik|pln|telkom|indihome|biznet|aws|google\s*cloud|google\s*workspace|meta\s*ads|facebook\s*ads|tiktok\s*ads|google\s*ads|canva|slack|zoom|notion|saas|langganan|subscription|asuransi|notaris|akuntan|konsultan)", re.I)),
    ("OP_OUT_COGS", re.compile(r"(supplier|bahan\s*baku|kulakan|pembelian\s*stok|inventory|kemasan|packaging|ongkir|ekspedisi|jne|jnt|sicepat|lalamove|deliveree|cargo|import|bea\s*cukai|vendor|pabrik|gudang|distribusi|distributor|material)", re.I)),
]

SUB_TAGS = {
    "prive": re.compile(r"(prive|tarik\s*pemilik|pribadi|owner\s*draw|netflix|spotify|travelloka|tiket\.com|hotel\s*liburan)", re.I),
    "bankFee": re.compile(r"(biaya\s*adm|transfer\s*fee|bi-fast\s*fee|bunga\s*pinjaman|provisi|cicilan|angsuran|leasing|pinjaman|kredit\s*inv)", re.I),
    "recurring": re.compile(r"(aws|google\s*workspace|google\s*cloud|meta\s*ads|canva|zoom|notion|slack|biznet|indihome|pln|bpjs|sewa|biaya\s*adm|saas|langganan)", re.I),
}

MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "mei": "05", "may": "05",
    "jun": "06", "jul": "07", "agu": "08", "agt": "08", "aug": "08", "sep": "09",
    "okt": "10", "oct": "10", "nov": "11", "des": "12", "dec": "12",
}


def parse_number(val: Any) -> float:
    if isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val) if math.isfinite(val) else 0.0
    if not val:
        return 0.0
    s = str(val).replace("\u00a0", " ").strip()
    if not s or s in ("-", "--"):
        return 0.0
    # Strip Indonesian ", -" / ",-" exact-Rupiah suffix BEFORE trailing-minus sign check
    s = re.sub(r",\s*-\s*$", "", s)
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    if s.startswith("-") or s.endswith("-"):
        neg = True
        s = s.strip("-")
    s = re.sub(r"(?i)Rp\.?\s*|IDR\s*|\b(?:DB|DR|CR)\b|\s", "", s)
    last_comma = s.rfind(",")
    last_dot = s.rfind(".")
    if last_comma > -1 and last_dot > -1:
        if last_comma > last_dot:
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif last_comma > -1:
        after = len(s) - last_comma - 1
        s = s.replace(",", ".") if after in (1, 2) else s.replace(",", "")
    elif last_dot > -1:
        after = len(s) - last_dot - 1
        before = s[:last_dot]
        # Treat dot as thousands separator only when integer part is not "0" (so "0.500" stays 0.5)
        if after == 3 and s.count(".") >= 1 and before != "0":
            s = s.replace(".", "")
    try:
        n = float(s)
    except ValueError:
        return 0.0
    if not math.isfinite(n) or n == 0.0:
        return 0.0
    return -abs(n) if neg else n


def _safe_iso_date(year: int, month: int, day: int, fallback_year: int) -> str:
    try:
        return dt.date(year, month, day).isoformat()
    except ValueError:
        return f"{fallback_year:04d}-01-01"


def normalize_date(val: Any, default_year: Optional[int] = None) -> str:
    yr = int(default_year or dt.date.today().year)
    if not val:
        return f"{yr:04d}-01-01"
    s = str(val).strip().replace(",", "")
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        return _safe_iso_date(int(m.group(1)), int(m.group(2)), int(m.group(3)), yr)
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})", s)
    if m:
        y = int(f"20{m.group(3)}") if len(m.group(3)) == 2 else int(m.group(3))
        return _safe_iso_date(y, int(m.group(2)), int(m.group(1)), yr)
    m = re.match(r"^(\d{1,2})/(\d{1,2})$", s)
    if m:
        return _safe_iso_date(yr, int(m.group(2)), int(m.group(1)), yr)
    m = re.match(r"^(\d{1,2})[\s-]+([A-Za-z]+)[\s-]+(\d{4})", s)
    if m:
        mon = int(MONTH_MAP.get(m.group(2).lower()[:3], "01"))
        return _safe_iso_date(int(m.group(3)), mon, int(m.group(1)), yr)
    return f"{yr:04d}-01-01"


def _match_bank_signature(upper_text: str) -> Optional[str]:
    u = upper_text
    if "POCKET TRANSACTIONS HISTORY" in u or "PT BANK JAGO" in u or "WWW.JAGO.COM" in u:
        return "Bank Jago"
    if "PT BANK NEGARA INDONESIA" in u or ("LAPORAN MUTASI REKENING" in u and ("TAPLUS" in u or "BNI" in u)):
        return "BNI"
    if "TOTAL COINS DIDAPATKAN" in u or ("E-STATEMENT" in u and "GOPAY COINS" in u) or ("PT DOMPET ANAK BANGSA" in u and "E-STATEMENT" in u):
        return "GoPay"
    if "KOPRA BY MANDIRI" in u or ("ACCOUNT STATEMENT SUMMARY" in u and "POSTING DATE" in u):
        return "Mandiri Kopra"
    if "BANKMANDIRI.CO.ID" in u or "MANDIRI CALL 14000" in u or "RINGKASAN / AT A GLANCE" in u or "MANDIRI TAB" in u:
        return "Mandiri Livin"
    if "REKENING GIRO" in u or "BANK CENTRAL ASIA" in u or ("MUTASI CR" in u and "MUTASI DB" in u and "CBG" in u):
        return "BCA"
    if "NO. REKENING SEABANK" in u or "CS@SEABANK.CO.ID" in u or "PT BANK SEABANK" in u:
        return "SeaBank"
    if "TRANSFER UANG DI FLIP" in u or ("RIWAYAT TRANSAKSI" in u and "METODE PEMBAYARAN" in u and "ID TRANSAKSI" in u):
        return "Flip"
    checks = [
        (("PT BANK RAKYAT INDONESIA", "BRI.CO.ID", "BRIMO", "QLOLA"), "BRI"),
        (("PT BANK SYARIAH INDONESIA", "BANKBSI.CO.ID", "BYOND BY BSI", "BSI MOBILE"), "BSI"),
        (("BANK SYARIAH NASIONAL", "BSN SYARIAH"), "BSN"),
        (("PT BANK TABUNGAN NEGARA", "BALE BY BTN", "BTN.CO.ID"), "BTN"),
        (("PT BANK DIGITAL BCA", "BLUBYBCA", "BLU BY BCA"), "Blu by BCA"),
        (("PT BANK CIMB NIAGA", "OCTO MOBILE", "OCTO CLICKS", "BIZCHANNEL"), "CIMB Niaga"),
        (("PT BANK SMBC INDONESIA", "PT BANK BTPN", "JENIUS"), "Jenius"),
        (("PT BANK PERMATA", "PERMATAMOBILE", "PERMATANET"), "PermataBank"),
        (("PT BANK OCBC", "OCBC NISP", "OCBC MOBILE"), "OCBC"),
        (("PT BANK DANAMON", "D-BANK PRO"), "Danamon"),
        (("PT BANK MEGA", "M-SMILE"), "Bank Mega"),
        (("PT BANK MUAMALAT",), "Bank Muamalat"),
        (("PT BANK PANIN",), "Panin Bank"),
        (("PT BANK MAYBANK", "M2U ID"), "Maybank"),
        (("PT SUPER BANK INDONESIA", "SUPERBANK"), "Superbank"),
        (("PT BANK NEO COMMERCE", "NEOBANK"), "Bank Neo (BNC)"),
        (("PT KROM BANK INDONESIA", "KROM BANK"), "Krom Bank"),
        (("PT ALLO BANK INDONESIA", "ALLO BANK"), "Allo Bank"),
        (("PT AIRPAY INTERNATIONAL", "SHOPEEPAY", "SHOPEE SELLER"), "ShopeePay"),
        (("PT ESPAY DEBIT INDONESIA", "DANA BISNIS", "DANA INDONESIA", "DANA.ID"), "DANA"),
        (("PT VISIONET INTERNASIONAL", "OVO CASH", "OVO.ID"), "OVO"),
        (("PT FINTEK KARYA NUSANTARA", "LINKAJA"), "LinkAja"),
        (("GRABMERCHANT", "GRABFOOD"), "GrabMerchant"),
    ]
    for keywords, name in checks:
        if any(k in u for k in keywords):
            return name
    # Word-boundary fallback prevents substring false positives like PABRIK->BRI, NOVO->OVO, DANA PROYEK->DANA
    fallback = [
        (r"\b(MYBCA|KLIKBCA|BCA|CENTRAL ASIA)\b", "BCA"),
        (r"\b(KOPRA|MANDIRI)\b", "Mandiri Kopra"),
        (r"\b(BNI|BNIDIRECT|WONDR)\b", "BNI"),
        (r"\bBRI\b", "BRI"),
        (r"\b(SYARIAH INDONESIA|BSI)\b", "BSI"),
        (r"\bBSN\b", "BSN"),
        (r"\bBTN\b", "BTN"),
        (r"\bCIMB\b", "CIMB Niaga"),
        (r"\bPERMATA\b", "PermataBank"),
        (r"\bOCBC\b", "OCBC"),
        (r"\bDANAMON\b", "Danamon"),
        (r"\bJAGO\b", "Bank Jago"),
        (r"\b(GOPAY|GOBIZ)\b", "GoPay"),
        (r"\bSHOPEEPAY\b", "ShopeePay"),
        (r"\b(DANA\s+BISNIS|DANA\s+INDONESIA|E-WALLET\s+DANA)\b", "DANA"),
        (r"\bOVO\b", "OVO"),
    ]
    for pattern, name in fallback:
        if re.search(pattern, u):
            return name
    return None


def detect_bank_from_text(txt: str, header_text: Optional[str] = None, source_name: str = "") -> str:
    # Prioritize statement header block and filename BEFORE scanning transaction rows
    if header_text:
        hit = _match_bank_signature(header_text.upper())
        if hit:
            return hit
    if source_name:
        # Normalize underscores/hyphens so filenames like mutasi_bca.csv match word boundaries
        norm_name = re.sub(r"[_\-.]+", " ", source_name).upper()
        hit = _match_bank_signature(norm_name)
        if hit:
            return hit
    hit = _match_bank_signature((txt or "").upper())
    return hit or "Bank / E-Wallet Umum"


def auto_map_headers(headers: List[str]) -> Dict[str, int]:
    norm = [str(h or "").strip().lower() for h in headers]

    def find_idx(pattern: str) -> int:
        rx = re.compile(pattern, re.I)
        for idx, h in enumerate(norm):
            if rx.search(h):
                return idx
        return -1

    return {
        "date": find_idx(r"(tanggal|date|tgl|posting|waktu)"),
        "desc": find_idx(r"(keterangan|remark|desc|uraian|berita|merchant|catatan|detail|transaksi|aktivitas)"),
        "debit": find_idx(r"\b(debit|debet|keluar|out|penarikan|pengeluaran|db|withdrawal)\b|mutasi\s*deb"),
        "credit": find_idx(r"\b(kredit|credit|masuk|in|setoran|pemasukan|cr|deposit)\b|mutasi\s*kre"),
        "amount": find_idx(r"(jumlah|amount|mutasi|nominal|nilai)"),
        "type": find_idx(r"\b(tipe|type|jenis|dk|d/k|db/cr|cr/db|arah|posisi)\b"),
        "bal": find_idx(r"(saldo|balance)"),
    }


def _detect_delimiter(sample: str) -> str:
    counts = {
        "\t": sample.count("\t"),
        ";": sample.count(";"),
        "|": sample.count("|"),
        ",": sample.count(","),
    }
    best = max(counts, key=lambda d: counts[d])
    return best if counts[best] > 0 else ","


def _should_reverse_order(txs: List[Dict[str, Any]]) -> bool:
    if len(txs) < 2:
        return False
    if txs[0]["date"] > txs[-1]["date"]:
        return True
    if txs[0]["date"] < txs[-1]["date"]:
        return False
    # Same-day statement: infer direction from running balances if available
    with_bal = [t for t in txs if t.get("balance") is not None]
    if len(with_bal) >= 2:
        fwd_ok = 0
        rev_ok = 0
        for a, b in zip(with_bal, with_bal[1:]):
            if abs((a["balance"] + b["credit"] - b["debit"]) - b["balance"]) <= 1.0:
                fwd_ok += 1
            if abs((b["balance"] + a["credit"] - a["debit"]) - a["balance"]) <= 1.0:
                rev_ok += 1
        if rev_ok > fwd_ok:
            return True
    return False


def parse_delimited_text(text: str, source_name: str = "statement.csv") -> Dict[str, Any]:
    clean_text = text.replace("\r\n", "\n").replace("\r", "\n")
    non_empty = [ln for ln in clean_text.split("\n") if ln.strip()]
    if not non_empty:
        return {"txs": [], "meta": {"bank": "CSV", "source": source_name}}

    sample = "\n".join(non_empty[:15])
    delim = _detect_delimiter(sample)

    # Parse full text directly so multiline quoted CSV fields stay intact
    reader = csv.reader(io.StringIO(clean_text), delimiter=delim)
    rows = [[cell.strip() for cell in row] for row in reader if any(c.strip() for c in row)]
    if not rows:
        return {"txs": [], "meta": {"bank": "CSV", "source": source_name}}

    header_idx = -1
    for i in range(min(len(rows), 20)):
        joined = " ".join(rows[i]).lower()
        if re.search(r"(tanggal|date|tgl|posting|waktu)", joined) and re.search(
            r"(keterangan|remark|desc|uraian|berita|jumlah|amount|debit|kredit|credit|mutasi|nominal)", joined
        ):
            header_idx = i
            break

    # Extract header block above table to avoid transaction descriptions hijacking bank detection
    pre_header_text = "\n".join(" ".join(r) for r in rows[: max(0, header_idx)])
    bank = detect_bank_from_text(clean_text[:2000], header_text=pre_header_text, source_name=source_name)

    headers = rows[header_idx] if header_idx >= 0 else [f"Kolom {i+1}" for i in range(len(rows[0]))]
    data_rows = rows[header_idx + 1 :] if header_idx >= 0 else rows
    col_map = auto_map_headers(headers)

    if col_map["date"] < 0 or (col_map["debit"] < 0 and col_map["credit"] < 0 and col_map["amount"] < 0):
        return {"txs": [], "meta": {"bank": bank, "source": source_name, "needs_mapping": True}}

    txs: List[Dict[str, Any]] = []
    for row in data_rows:
        if len(row) < 2:
            continue
        raw_date = row[col_map["date"]] if col_map["date"] < len(row) else ""
        # Skip summary/footer rows only when date column itself is non-date summary text
        if not raw_date or re.search(r"^(saldo\s*(awal|akhir)|total\s*(mutasi|debit|kredit)|jumlah\s*transaksi)", raw_date.strip(), re.I):
            continue
        desc = (
            row[col_map["desc"]]
            if (0 <= col_map["desc"] < len(row) and row[col_map["desc"]])
            else " ".join(c for idx, c in enumerate(row) if idx != col_map["date"])
        ) or "Transaksi"
        debit = 0.0
        credit = 0.0
        if col_map["debit"] >= 0 or col_map["credit"] >= 0:
            debit = abs(parse_number(row[col_map["debit"]])) if (0 <= col_map["debit"] < len(row)) else 0.0
            credit = abs(parse_number(row[col_map["credit"]])) if (0 <= col_map["credit"] < len(row)) else 0.0
        elif 0 <= col_map["amount"] < len(row):
            raw_amt = row[col_map["amount"]]
            raw_type = row[col_map["type"]] if (0 <= col_map["type"] < len(row)) else ""
            val = parse_number(raw_amt)
            type_is_cr = bool(re.search(r"\b(cr|c|k|kredit|credit|masuk|in|terima|top\s*up|refund)\b", raw_type, re.I))
            type_is_db = bool(re.search(r"\b(db|dr|d|debit|debet|keluar|out|bayar|kirim|tarik)\b", raw_type, re.I))
            amt_is_db = bool(re.search(r"\b(db|dr|debit|debet)\b", raw_amt, re.I))
            amt_is_cr = bool(re.search(r"\b(cr|kredit|credit)\b", raw_amt, re.I))
            if type_is_cr and not type_is_db:
                credit = abs(val)
            elif type_is_db and not type_is_cr:
                debit = abs(val)
            elif amt_is_db and not amt_is_cr:
                debit = abs(val)
            elif amt_is_cr and not amt_is_db:
                credit = abs(val)
            elif val < 0:
                debit = abs(val)
            else:
                credit = abs(val)
        if debit == 0.0 and credit == 0.0:
            continue
        bal = parse_number(row[col_map["bal"]]) if (0 <= col_map["bal"] < len(row) and row[col_map["bal"]]) else None
        txs.append({
            "date": normalize_date(raw_date),
            "desc": re.sub(r"\s+", " ", desc).strip(),
            "debit": round(debit, 2),
            "credit": round(credit, 2),
            "balance": round(bal, 2) if bal is not None else None,
            "bank": bank,
            "source": source_name,
        })

    if _should_reverse_order(txs):
        txs.reverse()

    return {"txs": txs, "meta": {"bank": bank, "source": source_name}}


def classify_tx(tx: Dict[str, Any]) -> str:
    desc = tx.get("desc", "")
    # Pure credit inflows should not be classified as OP_OUT_COGS / OP_OUT_FIXED
    is_inflow = tx["credit"] > 0 and tx["debit"] == 0
    for cat, rx in CAT_RULES:
        if is_inflow and cat in ("OP_OUT_COGS", "OP_OUT_FIXED"):
            continue
        if rx.search(desc):
            return cat
    return "OP_IN" if is_inflow else "OP_OUT_COGS"


def audit_file_balance(txs: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    opening = meta.get("opening")
    if opening is None and txs and txs[0].get("balance") is not None:
        opening = round(txs[0]["balance"] - txs[0]["credit"] + txs[0]["debit"], 2)
    mismatches = 0
    running = opening
    for t in txs:
        if running is not None:
            running = round(running + t["credit"] - t["debit"], 2)
            if t.get("balance") is not None and abs(running - t["balance"]) > 1.0:
                t["balMismatch"] = True
                mismatches += 1
                running = t["balance"]
    sum_cr = sum(t["credit"] for t in txs)
    sum_db = sum(t["debit"] for t in txs)
    cr_diff = abs(sum_cr - meta["totalCr"]) if "totalCr" in meta else 0.0
    db_diff = abs(sum_db - meta["totalDb"]) if "totalDb" in meta else 0.0
    has_cash_bal = bool(
        "closing" in meta or "opening" in meta or any(t.get("balance") is not None for t in txs)
    )
    closing = meta["closing"] if "closing" in meta else (running if running is not None else 0.0)
    return {
        "bank": meta.get("bank", "File"),
        "source": meta.get("source", "upload"),
        "txCount": len(txs),
        "hasCashBal": has_cash_bal,
        "opening": round(opening, 2) if opening is not None else 0.0,
        "closing": round(closing, 2),
        "minDate": txs[0]["date"] if txs else "",
        "maxDate": txs[-1]["date"] if txs else "",
        "mismatches": mismatches,
        "crDiff": round(cr_diff, 2),
        "dbDiff": round(db_diff, 2),
        "isPerfect": mismatches == 0 and cr_diff < 1.0 and db_diff < 1.0,
    }


def _safe_fromisoformat(date_str: str) -> dt.date:
    try:
        return dt.date.fromisoformat(date_str)
    except ValueError:
        return dt.date(dt.date.today().year, 1, 1)


def process_datasets(parsed_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    file_audits: List[Dict[str, Any]] = []
    all_txs: List[Dict[str, Any]] = []
    for item in parsed_list:
        txs = item.get("txs", [])
        meta = item.get("meta", {})
        if not txs:
            continue
        file_audits.append(audit_file_balance(txs, meta))
        all_txs.extend(txs)

    # Deduplicate overlapping exports of the SAME bank using full normalized description
    seen: Dict[str, str] = {}
    deduped: List[Dict[str, Any]] = []
    dup_count = 0
    file_kept_counts: Dict[str, int] = {}
    for idx, t in enumerate(all_txs):
        src = t.get("source", "file")
        bank = t.get("bank", "Bank")
        full_desc = re.sub(r"\s+", " ", t.get("desc", "")).strip().upper()
        key = f"{bank}|{t['date']}|{round(t['debit']*100)}|{round(t['credit']*100)}|{full_desc}"
        if key in seen and seen[key] != src:
            dup_count += 1
            continue
        seen.setdefault(key, src)
        file_kept_counts[src] = file_kept_counts.get(src, 0) + 1
        cat = t.get("cat") if t.get("cat") in CATEGORIES else classify_tx(t)
        entry = dict(t)
        entry["id"] = idx + 1
        entry["cat"] = cat
        entry["balMismatch"] = bool(t.get("balMismatch", False))
        deduped.append(entry)

    deduped.sort(key=lambda x: (x["date"], x["id"]))

    # Cross-bank internal transfer netting within +/- 1 day (requires DIFFERENT banks/sources to prevent same-account revenue/COGS wipeout)
    dates_obj = [_safe_fromisoformat(t["date"]) for t in deduped]
    credits_by_amt: Dict[float, List[int]] = {}
    for j, b in enumerate(deduped):
        if b["cat"] != "INTERNAL" and b["credit"] > 0:
            credits_by_amt.setdefault(b["credit"], []).append(j)
    transfer_hint = re.compile(r"(transfer|trf|pindah|overbook|top\s*up|switching|antar\s*rek|dari\s+bca|dari\s+mandiri|dari\s+bni|dari\s+bri|ke\s+bank|ke\s+jago)", re.I)
    for i, a in enumerate(deduped):
        if a["cat"] == "INTERNAL" or a["debit"] <= 0:
            continue
        candidates = credits_by_amt.get(a["debit"], ())
        if not candidates:
            continue
        for j in candidates:
            if i == j or deduped[j]["cat"] == "INTERNAL":
                continue
            b = deduped[j]
            # Must be across different banks (or explicit transfer keyword on both sides)
            same_bank = a["bank"] == b["bank"] and a["source"] == b["source"]
            if same_bank:
                continue
            if not (transfer_hint.search(a.get("desc", "")) or transfer_hint.search(b.get("desc", ""))):
                continue
            if abs((dates_obj[i] - dates_obj[j]).days) <= 1:
                a["cat"] = "INTERNAL"
                b["cat"] = "INTERNAL"
                break

    # Cross-wallet pass-through detection (GoPay/Flip funded by bank)
    pass_through = 0
    matched_bank_idx = set()
    for i, a in enumerate(deduped):
        if a["cat"] == "INTERNAL" or a["debit"] <= 0:
            continue
        is_gopay_jago = ("GoPay" in a["bank"]) and bool(re.search(r"\[[^\]]*(Jago|Tabungan)", a["desc"], re.I))
        is_flip_bank = ("Flip" in a["bank"]) and bool(re.search(r"\[via\s+(Mandiri|BNI|BCA|BRI|Jago|SeaBank)", a["desc"], re.I))
        if not (is_gopay_jago or is_flip_bank):
            continue
        for j, b in enumerate(deduped):
            if i == j or j in matched_bank_idx or b["bank"] == a["bank"] or b["debit"] <= 0:
                continue
            if abs((dates_obj[i] - dates_obj[j]).days) > 1:
                continue
            diff = abs(b["debit"] - a["debit"])
            if (is_gopay_jago and diff == 0 and "Jago" in b["bank"]) or (is_flip_bank and 0 <= diff <= 999):
                a["cat"] = "INTERNAL"
                matched_bank_idx.add(j)
                pass_through += 1
                break

    # Prevent double-counting opening/closing balance when overlapping exports of the same bank are uploaded
    active_cash_audits = [
        fa for fa in file_audits
        if fa["hasCashBal"] and file_kept_counts.get(fa["source"], 0) > 0
    ]
    # Group by bank: take earliest opening and latest closing per bank
    by_bank: Dict[str, List[Dict[str, Any]]] = {}
    for fa in active_cash_audits:
        by_bank.setdefault(fa["bank"], []).append(fa)
    opening = 0.0
    closing = 0.0
    for fas in by_bank.values():
        fas_sorted_open = sorted(fas, key=lambda x: x["minDate"])
        fas_sorted_close = sorted(fas, key=lambda x: x["maxDate"])
        opening += fas_sorted_open[0]["opening"]
        closing += fas_sorted_close[-1]["closing"]
    opening = round(opening, 2)
    closing = round(closing, 2)

    mismatches = sum(fa["mismatches"] for fa in file_audits)
    bank_label = (
        file_audits[0]["bank"]
        if len(file_audits) == 1
        else f"{len(file_audits)} File ({', '.join(dict.fromkeys(fa['bank'].replace(' PDF', '') for fa in file_audits))})"
    ) if file_audits else "Kosong"

    return {
        "txs": deduped,
        "fileAudits": file_audits,
        "audit": {
            "bank": bank_label,
            "opening": opening,
            "closing": closing,
            "mismatches": mismatches,
            "dupCount": dup_count,
            "passThroughCount": pass_through,
            "internalCount": sum(1 for t in deduped if t["cat"] == "INTERNAL"),
            "isPerfect": all(fa["isPerfect"] for fa in file_audits) if file_audits else True,
        },
    }


def compute_analytics(state: Dict[str, Any]) -> Dict[str, Any]:
    txs = state["txs"]
    months: Dict[str, Dict[str, Any]] = {}
    in_map: Dict[str, float] = {}
    out_map: Dict[str, float] = {}
    recur_map: Dict[str, Dict[str, Any]] = {}
    op_in = op_cogs = op_fixed = fin_in = fin_out = 0.0
    prive_sum = bank_fee_sum = week4_out = total_op_out = 0.0

    for t in txs:
        ym = t["date"][:7]
        months.setdefault(ym, {"ym": ym, "inOp": 0.0, "outOp": 0.0, "net": 0.0})
        if t["cat"] == "INTERNAL":
            continue
        day = int(t["date"][8:10]) if len(t["date"]) >= 10 else 1
        entity = re.sub(r"(?i)\d{4,}|INV[-\s]?\w+|TRSF E-BANKING (CR|DB)|SETTLEMENT|PELUNASAN", "", t.get("desc", "Lainnya")).strip()[:28] or "Lainnya"

        if t["cat"] == "OP_IN":
            op_in += t["credit"]
            months[ym]["inOp"] += t["credit"]
            if t["credit"] > 0:
                in_map[entity] = in_map.get(entity, 0.0) + t["credit"]
        elif t["cat"] == "OP_OUT_COGS":
            op_cogs += t["debit"]
            months[ym]["outOp"] += t["debit"]
            if t["debit"] > 0:
                out_map[entity] = out_map.get(entity, 0.0) + t["debit"]
        elif t["cat"] == "OP_OUT_FIXED":
            op_fixed += t["debit"]
            months[ym]["outOp"] += t["debit"]
            if t["debit"] > 0:
                out_map[entity] = out_map.get(entity, 0.0) + t["debit"]
        elif t["cat"] == "FIN_INV":
            fin_in += t["credit"]
            fin_out += t["debit"]
            if t["debit"] > 0:
                out_map[entity] = out_map.get(entity, 0.0) + t["debit"]

        if t["debit"] > 0 and t["cat"] in ("OP_OUT_COGS", "OP_OUT_FIXED"):
            total_op_out += t["debit"]
            if day >= 22:
                week4_out += t["debit"]
        if t["debit"] > 0 and SUB_TAGS["prive"].search(t.get("desc", "")):
            prive_sum += t["debit"]
        if t["debit"] > 0 and SUB_TAGS["bankFee"].search(t.get("desc", "")):
            bank_fee_sum += t["debit"]
        if t["debit"] > 0 and SUB_TAGS["recurring"].search(t.get("desc", "")):
            rec = recur_map.setdefault(entity, {"name": entity, "months": set(), "total": 0.0})
            rec["months"].add(ym)
            rec["total"] += t["debit"]

    month_arr = sorted(months.values(), key=lambda m: m["ym"])
    for m in month_arr:
        m["inOp"] = round(m["inOp"], 2)
        m["outOp"] = round(m["outOp"], 2)
        m["net"] = round(m["inOp"] - m["outOp"], 2)

    n_months = max(1, len(month_arr))
    op_net = op_in - op_cogs - op_fixed
    avg_op_in = op_in / n_months
    avg_op_cogs = op_cogs / n_months
    avg_op_fixed = op_fixed / n_months
    avg_op_net = op_net / n_months
    avg_debt = bank_fee_sum / n_months
    closing = state["audit"]["closing"]
    if not txs:
        runway_out: Any = "no_data"
    elif closing < 0:
        runway_out = 0.0
    elif avg_op_net < 0:
        runway_out = round(closing / abs(avg_op_net), 1) if closing > 0 else 0.0
    else:
        runway_out = "surplus"

    top_in = sorted(in_map.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_out = sorted(out_map.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top2_share = (sum(v for _, v in top_in[:2]) / op_in * 100.0) if op_in > 0 else 0.0
    week4_pct = (week4_out / total_op_out * 100.0) if total_op_out > 0 else 0.0
    # Require >= 2 distinct months to qualify as recurring burn (prevents 1-month annual rent false positive)
    recurring_items = [r for r in recur_map.values() if len(r["months"]) >= 2] if n_months >= 2 else []
    recurring_total = sum(r["total"] for r in recurring_items)

    radar = [
        {"key": "client_concentration", "level": "high" if top2_share >= 50 else ("med" if top2_share >= 35 else "ok"), "value_pct": round(top2_share, 1)},
        {"key": "owner_prive", "level": "high" if prive_sum > 0 else "ok", "amount_rp": round(prive_sum, 2)},
        {"key": "week4_crunch", "level": "med" if week4_pct >= 42 else "ok", "value_pct": round(week4_pct, 1)},
        {"key": "debt_and_bank_fee", "level": "med" if bank_fee_sum > (op_in * 0.05) else "ok", "amount_rp": round(bank_fee_sum, 2), "avg_month_rp": round(avg_debt, 2)},
        {"key": "recurring_burn", "level": "med" if (n_months >= 2 and recurring_total > (op_fixed * 0.25)) else "ok", "amount_rp": round(recurring_total, 2), "count": len(recurring_items)},
    ]

    gm_pct = max(5, min(95, round(((avg_op_in - avg_op_cogs) / avg_op_in) * 100))) if avg_op_in > 0 else 30

    return {
        "nMonths": n_months,
        "monthArr": month_arr,
        "opIn": round(op_in, 2),
        "opCogs": round(op_cogs, 2),
        "opFixed": round(op_fixed, 2),
        "opNet": round(op_net, 2),
        "finNet": round(fin_in - fin_out, 2),
        "avgOpIn": round(avg_op_in, 2),
        "avgOpCogs": round(avg_op_cogs, 2),
        "avgOpFixed": round(avg_op_fixed, 2),
        "avgOpNet": round(avg_op_net, 2),
        "avgDebt": round(avg_debt, 2),
        "closing": round(closing, 2),
        "runwayMonths": runway_out,
        "topIn": [[k, round(v, 2)] for k, v in top_in],
        "topOut": [[k, round(v, 2)] for k, v in top_out],
        "radar": radar,
        "financeCalculatorBaseline": {
            "cashRp": round(closing),
            "cashMillion": round(closing / 1e6, 2),
            "revMonthRp": round(avg_op_in),
            "revMonthMillion": round(avg_op_in / 1e6, 2),
            "gmPct": gm_pct,
            "fixedOpexRp": round(avg_op_fixed),
            "fixedOpexMillion": round(avg_op_fixed / 1e6, 2),
            "oldDebtMonthRp": round(avg_debt),
            "oldDebtMonthMillion": round(avg_debt / 1e6, 2),
        },
    }


def csv_safe_cell(val: Any) -> str:
    s = str("" if val is None else val).replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    s_check = s.lstrip(" \t\ufeff\u200b")
    if (s and s[0] in ("=", "+", "-", "@", "\t", "|")) or (s_check and s_check[0] in ("=", "+", "-", "@", "|")):
        s = "'" + s
    return s


def export_clean_csv(state: Dict[str, Any], out_path: Path) -> None:
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Tanggal", "Keterangan", "Bank", "Uang_Masuk", "Uang_Keluar", "Saldo", "Kelompok_Transaksi"])
        for t in state["txs"]:
            label = CATEGORIES.get(t["cat"], {"label": "Lainnya"})["label"]
            w.writerow([
                csv_safe_cell(t["date"]),
                csv_safe_cell(t["desc"]),
                csv_safe_cell(t["bank"]),
                t["credit"],
                t["debit"],
                "" if t.get("balance") is None else t["balance"],
                csv_safe_cell(label),
            ])


def mask_analytics_for_ai(state: Dict[str, Any], an: Dict[str, Any]) -> Dict[str, Any]:
    has_inflow = an["avgOpIn"] > 0 and an["opIn"] > 0
    if has_inflow:
        base = an["avgOpIn"]
        ratios: Dict[str, Optional[float]] = {
            "opInPct": 100.0,
            "opCogsPct": round(an["avgOpCogs"] / base * 100.0, 1),
            "opFixedPct": round(an["avgOpFixed"] / base * 100.0, 1),
            "opNetPct": round(an["avgOpNet"] / base * 100.0, 1),
            "debtFeePct": round(an["avgDebt"] / base * 100.0, 1),
        }
        top_in_share = [[f"Klien-{chr(65+i)}", round(v / an["opIn"] * 100.0, 1)] for i, (_, v) in enumerate(an["topIn"][:3])]
    else:
        ratios = {
            "opInPct": 0.0,
            "opCogsPct": None,
            "opFixedPct": None,
            "opNetPct": None,
            "debtFeePct": None,
        }
        top_in_share = []

    total_out = an["opCogs"] + an["opFixed"]
    top_out_share = (
        [[f"Supplier-{i+1}", round(v / total_out * 100.0, 1)] for i, (_, v) in enumerate(an["topOut"][:3])]
        if total_out > 0 else []
    )
    radar_masked = [
        {
            "key": r["key"],
            "level": r["level"],
            "triggered": r["level"] != "ok",
            **({"value_pct": r["value_pct"]} if "value_pct" in r else {}),
            **({"count": r["count"]} if "count" in r else {}),
        }
        for r in an["radar"]
    ]
    return {
        "masked": True,
        "nMonths": an["nMonths"],
        "source": "Rekening-Tersamar",
        "auditIsPerfect": state["audit"]["isPerfect"],
        "warning": None if has_inflow else "no_operating_inflow",
        "ratiosPctOfOpIn": ratios,
        "runwayMonths": an["runwayMonths"],
        "radarMasked": radar_masked,
        "topInSharePct": top_in_share,
        "topOutSharePct": top_out_share,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Binova Rekening Koran & Cash Parser CLI (Zero-Dependency Python Engine)")
    parser.add_argument("files", nargs="+", help="One or more CSV/TSV/TXT bank statement files")
    parser.add_argument("--out-csv", help="Optional path to export formula-safe cleaned CSV (cannot be combined with --mask)")
    parser.add_argument("--mask", action="store_true", help="Output privacy-masked ratios instead of exact Rupiah figures")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args(argv)

    if args.mask and args.out_csv:
        print(json.dumps({"error": "--mask cannot be combined with --out-csv to prevent writing unmasked PII/Rupiah data to disk."}), file=sys.stderr)
        return 2

    parsed_list = []
    for fp in args.files:
        p = Path(fp)
        if not p.exists():
            print(json.dumps({"error": f"File not found: {fp}"}), file=sys.stderr)
            return 2
        if p.suffix.lower() in (".pdf", ".xlsx", ".xls"):
            print(json.dumps({"error": f"Binary {p.suffix} is not supported in zero-dependency CLI. Export to CSV/TSV or use https://binovainstitute.com/cash-parser/."}), file=sys.stderr)
            return 3
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        parsed_list.append(parse_delimited_text(txt, p.name))

    state = process_datasets(parsed_list)
    an = compute_analytics(state)
    if args.out_csv:
        export_clean_csv(state, Path(args.out_csv))

    output = mask_analytics_for_ai(state, an) if args.mask else {
        "audit": state["audit"],
        "fileAudits": state["fileAudits"],
        "analytics": an,
        "txCount": len(state["txs"]),
    }
    print(json.dumps(output, indent=2 if args.pretty else None, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
