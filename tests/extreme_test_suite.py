#!/usr/bin/env python3
"""
3-Round Extreme Test Suite for Binova Rekening Koran & Cash Parser (v1.1.0)
Includes full multiagent red-team regression coverage.
Run: python3 tests/extreme_test_suite.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import parse_statement as ps  # noqa: E402


def round_1_functional_and_adversarial() -> None:
    print("=== ROUND 1: Functional, Edge-Case & Adversarial Tests ===")
    # 1.1 All 24 Indonesian bank & e-wallet detections + anti-cross-contamination
    bank_cases = [
        ("PT BANK JAGO Pocket Transactions History", "Bank Jago"),
        ("PT BANK NEGARA INDONESIA TAPLUS", "BNI"),
        ("PT DOMPET ANAK BANGSA E-STATEMENT GoPay Coins", "GoPay"),
        ("KOPRA BY MANDIRI Account Statement Summary", "Mandiri Kopra"),
        ("BANKMANDIRI.CO.ID Ringkasan / At a Glance", "Mandiri Livin"),
        ("BANK CENTRAL ASIA REKENING GIRO", "BCA"),
        ("PT BANK SEABANK cs@seabank.co.id", "SeaBank"),
        ("TRANSFER UANG DI FLIP Riwayat Transaksi", "Flip"),
        ("PT BANK RAKYAT INDONESIA BRIMO", "BRI"),
        ("PT BANK SYARIAH INDONESIA BYOND BY BSI", "BSI"),
        ("BANK SYARIAH NASIONAL BSN SYARIAH", "BSN"),
        ("PT BANK TABUNGAN NEGARA BALE BY BTN", "BTN"),
        ("PT BANK DIGITAL BCA BLU BY BCA", "Blu by BCA"),
        ("PT BANK CIMB NIAGA OCTO MOBILE", "CIMB Niaga"),
        ("PT BANK SMBC INDONESIA JENIUS", "Jenius"),
        ("PT BANK PERMATA PERMATAMOBILE", "PermataBank"),
        ("PT BANK OCBC NISP OCBC MOBILE", "OCBC"),
        ("PT BANK DANAMON D-BANK PRO", "Danamon"),
        ("PT SUPER BANK INDONESIA SUPERBANK", "Superbank"),
        ("PT BANK NEO COMMERCE NEOBANK", "Bank Neo (BNC)"),
        ("PT AIRPAY INTERNATIONAL SHOPEEPAY", "ShopeePay"),
        ("PT ESPAY DEBIT INDONESIA DANA BISNIS", "DANA"),
        ("PT VISIONET INTERNASIONAL OVO CASH", "OVO"),
        ("PT FINTEK KARYA NUSANTARA LINKAJA", "LinkAja"),
    ]
    for sample, expected in bank_cases:
        got = ps.detect_bank_from_text(sample)
        assert got == expected, f"Bank detection failed for {expected}: got {got}"

    # Anti-cross-contamination & word-boundary checks
    bca_hijack = (
        "BANK CENTRAL ASIA - REKENING GIRO\n"
        "Tanggal,Keterangan,Debit,Kredit,Saldo\n"
        "01/11/2026,TRANSFER KE PT BANK JAGO WWW.JAGO.COM,500000,0,9500000\n"
    )
    assert ps.parse_delimited_text(bca_hijack, "mutasi_bca.csv")["meta"]["bank"] == "BCA"
    assert ps.detect_bank_from_text("PEMBAYARAN PABRIK TEKSTIL NOVO DANA PROYEK") == "Bank / E-Wallet Umum"
    print(f"  [PASS] 1.1 Bank Detection ({len(bank_cases)}/24) + Anti-Cross-Contamination")

    # 1.2 Number & Date fuzzing (incl invalid calendar dates, DR, "Rp 1.250.000,-", 0.500, bool)
    num_cases = [
        ("1.250.000,50", 1250000.5),
        ("1,250,000.50", 1250000.5),
        ("Rp 45.000.000", 45000000.0),
        ("Rp 1.250.000,-", 1250000.0),
        ("(500.000)", -500000.0),
        ("750,000.00-", -750000.0),
        ("IDR 12.500 DB", 12500.0),
        ("500.000 DR", 500000.0),
        ("0.500", 0.5),
        (True, 0.0),
        ("-", 0.0),
        ("invalid_text", 0.0),
    ]
    for raw, exp in num_cases:
        got = ps.parse_number(raw)
        assert abs(got - exp) < 1e-6, f"parse_number({raw!r}) = {got}, expected {exp}"

    for bad_date in ("31/02/2026", "32/13/2026", "29/02/2025", "2026-00-00", "00/01/2026"):
        iso = ps.normalize_date(bad_date, default_year=2026)
        assert iso == "2026-01-01", f"Bad date not safely normalized: {bad_date} -> {iso}"
    assert ps.normalize_date("15-Agu-2026") == "2026-08-15"
    print("  [PASS] 1.2 Number & Invalid Calendar Date Fuzzing (Zero Crashes)")

    # 1.3 Formula injection bypasses (space, newline, pipe, BOM), pipe delimiter, Nominal+Tipe K, same-day reverse order
    for payload in ("=CMD|' /C calc'!A0", " =CMD|' /C calc'!A0", "  +1+1", "\n=1+1", "\r=1+1", "|calc", "\ufeff=1+1"):
        safe = ps.csv_safe_cell(payload)
        assert safe.startswith("'"), f"Formula injection bypassed for {payload!r}: {safe!r}"

    pipe_csv = (
        "Tanggal|Uraian|Nominal|Tipe|Saldo\n"
        "01/11/2026|PELUNASAN KLIEN|-50.000.000|K|150.000.000\n"
        "02/11/2026|SUPPLIER BAHAN BAKU|20.000.000|D|130.000.000\n"
    )
    p_pipe = ps.parse_delimited_text(pipe_csv, "pipe.csv")
    assert len(p_pipe["txs"]) == 2 and p_pipe["txs"][0]["credit"] == 50_000_000.0 and p_pipe["txs"][1]["debit"] == 20_000_000.0

    # Same-day reverse chronological auto-flip
    rev_same_day = (
        "Tanggal,Keterangan,Debit,Kredit,Saldo\n"
        "05/11/2026,Tx3 late,100000,0,1000000\n"
        "05/11/2026,Tx2 mid,200000,0,1100000\n"
        "05/11/2026,Tx1 early,0,300000,1300000\n"
    )
    p_rev = ps.parse_delimited_text(rev_same_day, "rev_same_day.csv")
    st_rev = ps.process_datasets([p_rev])
    assert st_rev["audit"]["isPerfect"] and st_rev["txs"][0]["desc"] == "Tx1 early"
    print("  [PASS] 1.3 Formula Injection Hardening, Pipe Delimiter, K Polarity & Same-Day Flip")

    # 1.4 Credit refund mentioning SUPPLIER stays OP_IN & empty input graceful
    assert ps.classify_tx({"desc": "REFUND SUPPLIER BAHAN BAKU", "credit": 1000000, "debit": 0}) == "OP_IN"
    assert ps.parse_delimited_text("", "empty.csv")["txs"] == []
    print("  [PASS] 1.4 Credit Refund Classification & Empty Input Handling")


def round_2_scale_multifile_interop() -> None:
    print("=== ROUND 2: Scale (25,000 Rows), Multi-File Reconciliation & Interop ===")
    # 2.1 25,000-row fractional stress test
    rows = ["Tanggal,Keterangan,Debit,Kredit,Saldo"]
    bal = 1_000_000_000.00
    for i in range(25_000):
        day = (i % 28) + 1
        mon = ((i // 28) % 12) + 1
        if i % 2 == 0:
            cr, db = 500_000.33, 0.0
            desc = f"SETTLEMENT QRIS BATCH {i}"
        else:
            cr, db = 0.0, 400_000.67
            desc = f"SUPPLIER BAHAN BAKU INV {i}"
        bal = round(bal + cr - db, 2)
        rows.append(f"{day:02d}/{mon:02d}/2026,{desc},{db},{cr},{bal}")
    t0 = time.perf_counter()
    parsed_big = ps.parse_delimited_text("\n".join(rows), "stress_25k_bca.csv")
    state_big = ps.process_datasets([parsed_big])
    ps.compute_analytics(state_big)
    elapsed = time.perf_counter() - t0
    assert len(state_big["txs"]) == 25_000 and state_big["audit"]["isPerfect"] and elapsed < 5.0
    print(f"  [PASS] 2.1 25,000-Row Fractional Stress Test ({elapsed:.2f}s, Rp0 diff)")

    # 2.2 Anti-double-count closing balance + anti-false-positive same-bank netting + cross-bank transfer + GoPay/Jago
    f1 = ps.parse_delimited_text(
        "PT BANK CENTRAL ASIA\nTanggal,Keterangan,Debit,Kredit,Saldo\n"
        "02/11/2026,TRSF E-BANKING CR KLIEN A,0,100000000,200000000\n"
        "02/11/2026,BAYAR SUPPLIER BAHAN BAKU X,100000000,0,100000000\n"
        "05/11/2026,TRANSFER KE BANK JAGO SENDIRI,30000000,0,70000000\n",
        "bca_nov.csv",
    )
    f1_dup = ps.parse_delimited_text(
        "PT BANK CENTRAL ASIA\nTanggal,Keterangan,Debit,Kredit,Saldo\n"
        "02/11/2026,TRSF E-BANKING CR KLIEN A,0,100000000,200000000\n"
        "02/11/2026,BAYAR SUPPLIER BAHAN BAKU X,100000000,0,100000000\n"
        "05/11/2026,TRANSFER KE BANK JAGO SENDIRI,30000000,0,70000000\n",
        "bca_nov_copy.csv",
    )
    f2 = ps.parse_delimited_text(
        "PT BANK JAGO\nTanggal,Keterangan,Debit,Kredit,Saldo\n"
        "05/11/2026,TERIMA TRANSFER DARI BCA,0,30000000,50000000\n"
        "07/11/2026,PAYMENT WITH JAGO PAY MERCHANT X,250000,0,49750000\n",
        "jago_nov.csv",
    )
    f3 = ps.parse_delimited_text(
        "PT DOMPET ANAK BANGSA E-STATEMENT\nTanggal,Keterangan,Debit,Kredit\n"
        "07/11/2026,MERCHANT X [Kantong Jago],250000,0\n",
        "gopay_nov.csv",
    )
    st_multi = ps.process_datasets([f1, f1_dup, f2, f3])
    assert st_multi["audit"]["dupCount"] == 3
    # Closing balance MUST be BCA (70M) + Jago (49.75M) = 119.75M (NOT doubled BCA 140M + 49.75M!)
    assert st_multi["audit"]["closing"] == 119_750_000.0, f"Balance double-counted: {st_multi['audit']['closing']}"
    assert st_multi["audit"]["passThroughCount"] == 1
    assert st_multi["audit"]["internalCount"] == 3  # 2 cross-bank transfer + 1 GoPay/Jago pass-through
    an_multi = ps.compute_analytics(st_multi)
    # Same-bank Rp100M client inflow & Rp100M supplier outflow MUST NOT be falsely netted!
    assert an_multi["opIn"] == 100_000_000.0, f"Same-bank inflow falsely netted: {an_multi['opIn']}"
    assert an_multi["opCogs"] == 100_250_000.0, f"COGS mismatch: {an_multi['opCogs']}"
    print("  [PASS] 2.2 Anti-Double-Count Balance + Anti-False-Positive Netting + Pass-Through")

    # 2.3 Finance Calculator Handoff Schema & 1-month recurring guard
    base = an_multi["financeCalculatorBaseline"]
    for key in ("cashRp", "cashMillion", "revMonthRp", "revMonthMillion", "gmPct", "fixedOpexRp", "oldDebtMonthRp"):
        assert key in base
    rec_radar = [r for r in an_multi["radar"] if r["key"] == "recurring_burn"][0]
    assert rec_radar["level"] == "ok"
    print("  [PASS] 2.3 Finance Calculator JSON Handoff & 1-Month Recurring Guard")


def round_3_cleanroom_security_and_skill() -> None:
    print("=== ROUND 3: Clean-Room Cold-Start, Security/Privacy & Skill Audit ===")
    sample_a = ROOT / "examples" / "sample_b2b_3months.csv"
    sample_b = ROOT / "examples" / "sample_bsi_nominal_tipe.csv"
    cmd = [sys.executable, "-I", str(ROOT / "scripts" / "parse_statement.py"), str(sample_a), str(sample_b)]

    # 3.1 Isolated stdlib subprocess CLI test (python3 -I)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    assert data["audit"]["isPerfect"] is True and data["txCount"] == 23

    # 3.2 Masked privacy mode + radarMasked + zero-inflow anti-leak + --mask/--out-csv mutual exclusion
    proc_mask = subprocess.run(cmd + ["--mask"], capture_output=True, text=True, check=True)
    masked = json.loads(proc_mask.stdout)
    assert masked["masked"] is True and len(masked["radarMasked"]) == 5
    assert "NUSANTARA" not in proc_mask.stdout and "520000000" not in proc_mask.stdout

    # Zero-inflow mask leak test (must NOT leak raw Rp * 100!)
    zero_in = ps.parse_delimited_text("Tanggal,Keterangan,Debit,Kredit,Saldo\n01/11/2026,SEWA KANTOR,10000000,0,90000000\n", "zero.csv")
    st_zero = ps.process_datasets([zero_in])
    an_zero = ps.compute_analytics(st_zero)
    m_zero = ps.mask_analytics_for_ai(st_zero, an_zero)
    assert m_zero["ratiosPctOfOpIn"]["opInPct"] == 0.0 and m_zero["ratiosPctOfOpIn"]["opFixedPct"] is None
    assert "10000000" not in json.dumps(m_zero)

    # Mutual exclusion: --mask + --out-csv MUST exit non-zero
    with tempfile.TemporaryDirectory() as td:
        blocked = subprocess.run(cmd + ["--mask", "--out-csv", str(Path(td) / "leak.csv")], capture_output=True, text=True)
        assert blocked.returncode == 2 and not (Path(td) / "leak.csv").exists()
    print("  [PASS] 3.1 & 3.2 Isolated CLI (`python3 -I`), Zero-Inflow Privacy & Mutual Exclusion")

    # 3.3 Security & Hygiene Scan across repo (Zero GTM, zero em-dash, valid SKILL.md frontmatter)
    skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill_md.startswith("---\nname: binova-cash-parser\n"), "Invalid SKILL.md frontmatter"
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".py", ".csv", ".html", ".js"):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            forbidden_gtm = "GTM-" + "WZXT4Z7M"
            assert forbidden_gtm not in txt, f"GTM tracker leaked in {p}"
            if p.suffix == ".md":
                assert "\u2014" not in txt and "\u2013" not in txt, f"Em/En dash found in {p}"
    print("  [PASS] 3.3 Security, Zero-Tracker & SKILL.md Hygiene Audit")


if __name__ == "__main__":
    round_1_functional_and_adversarial()
    round_2_scale_multifile_interop()
    round_3_cleanroom_security_and_skill()
    print("\nALL 3 EXTREME TEST ROUNDS PASSED FOR binova-cash-parser (v1.1.0)!")
