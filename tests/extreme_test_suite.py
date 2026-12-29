#!/usr/bin/env python3
"""
3-Round Extreme Test Suite for Binova Rekening Koran & Cash Parser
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
    # 1.1 All 22+ Indonesian bank & e-wallet detections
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
    print(f"  [PASS] 1.1 Bank/E-Wallet Detection ({len(bank_cases)}/{len(bank_cases)})")

    # 1.2 Number parsing edge cases (ID, US, negative, parenthetical, DB/CR)
    num_cases = [
        ("1.250.000,50", 1250000.5),
        ("1,250,000.50", 1250000.5),
        ("Rp 45.000.000", 45000000.0),
        ("(500.000)", -500000.0),
        ("750,000.00-", -750000.0),
        ("IDR 12.500 DB", 12500.0),
        ("-", 0.0),
        ("", 0.0),
        ("invalid_text", 0.0),
    ]
    for raw, exp in num_cases:
        got = ps.parse_number(raw)
        assert abs(got - exp) < 1e-6, f"parse_number({raw!r}) = {got}, expected {exp}"
    print(f"  [PASS] 1.2 Number Parsing ({len(num_cases)}/{len(num_cases)})")

    # 1.3 Formula injection protection + malformed/empty CSV + Nominal+Tipe D/K + reverse chronological
    adv_csv = (
        "Tanggal;Uraian;Nominal;Tipe;Saldo\n"
        "25/11/2026;=CMD|' /C calc'!A0;10.000.000;D;90.000.000\n"
        "10/11/2026;+SUM(A1:A5) SUPPLIER;20.000.000;D;100.000.000\n"
        "01/11/2026;@HYPERLINK(\"http://evil\");50.000.000;K;120.000.000\n"
        "BAD_ROW_ONLY_ONE_COL\n"
        "Saldo Akhir;TOTAL MUTASI;0;D;90.000.000\n"
    )
    parsed = ps.parse_delimited_text(adv_csv, "bsi_adversarial.csv")
    assert len(parsed["txs"]) == 3, f"Expected 3 valid rows, got {len(parsed['txs'])}"
    # Chronological auto-reversal check
    assert parsed["txs"][0]["date"] == "2026-11-01" and parsed["txs"][-1]["date"] == "2026-11-25"
    state = ps.process_datasets([parsed])
    assert state["audit"]["isPerfect"], f"Expected Rp0 perfect audit, got {state['audit']}"

    with tempfile.TemporaryDirectory() as td:
        out_csv = Path(td) / "safe.csv"
        ps.export_clean_csv(state, out_csv)
        content = out_csv.read_text(encoding="utf-8-sig")
        assert "'=CMD" in content and "'+SUM" in content and "'@HYPERLINK" in content, "Formula injection was not neutralized!"
    print("  [PASS] 1.3 Adversarial Formula Injection, Reverse Chronological & Malformed Rows")

    # 1.4 Empty input graceful handling
    empty = ps.parse_delimited_text("", "empty.csv")
    assert empty["txs"] == []
    print("  [PASS] 1.4 Empty & Corrupt Input Graceful Handling")


def round_2_scale_multifile_interop() -> None:
    print("=== ROUND 2: Scale (10,000 Rows), Multi-File Dedup & Cross-Skill Interop ===")
    # 2.1 10,000-row stress test
    rows = ["Tanggal,Keterangan,Debit,Kredit,Saldo"]
    bal = 1_000_000_000
    for i in range(10_000):
        day = (i % 28) + 1
        mon = ((i // 28) % 12) + 1
        if i % 2 == 0:
            cr, db = 500_000, 0
            desc = f"SETTLEMENT QRIS BATCH {i}"
        else:
            cr, db = 0, 400_000
            desc = f"SUPPLIER BAHAN BAKU INV {i}"
        bal = bal + cr - db
        rows.append(f"{day:02d}/{mon:02d}/2026,{desc},{db},{cr},{bal}")
    big_csv = "\n".join(rows)
    t0 = time.perf_counter()
    parsed_big = ps.parse_delimited_text(big_csv, "stress_10k_bca.csv")
    state_big = ps.process_datasets([parsed_big])
    an_big = ps.compute_analytics(state_big)
    elapsed = time.perf_counter() - t0
    assert len(state_big["txs"]) == 10_000
    assert state_big["audit"]["isPerfect"], "10k row balance mismatch!"
    assert elapsed < 5.0, f"10k rows too slow: {elapsed:.2f}s"
    print(f"  [PASS] 2.1 10,000-Row Stress Test ({elapsed:.2f}s, Rp0 diff)")

    # 2.2 Multi-file dedup, internal transfer netting, GoPay/Jago pass-through
    f1 = ps.parse_delimited_text(
        "PT BANK CENTRAL ASIA\nTanggal,Keterangan,Debit,Kredit,Saldo\n"
        "02/11/2026,TRSF E-BANKING CR KLIEN A,0,100000000,200000000\n"
        "05/11/2026,TRANSFER KE BANK JAGO SENDIRI,30000000,0,170000000\n",
        "bca_nov.csv",
    )
    f1_dup = ps.parse_delimited_text(
        "PT BANK CENTRAL ASIA\nTanggal,Keterangan,Debit,Kredit,Saldo\n"
        "02/11/2026,TRSF E-BANKING CR KLIEN A,0,100000000,200000000\n"
        "05/11/2026,TRANSFER KE BANK JAGO SENDIRI,30000000,0,170000000\n",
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
    assert st_multi["audit"]["dupCount"] == 2, f"Expected 2 duplicate rows removed, got {st_multi['audit']['dupCount']}"
    assert st_multi["audit"]["passThroughCount"] == 1, f"Expected 1 pass-through caught, got {st_multi['audit']['passThroughCount']}"
    assert st_multi["audit"]["internalCount"] == 3, f"Expected 3 internal rows (2 transfer + 1 pass-through), got {st_multi['audit']['internalCount']}"
    an_multi = ps.compute_analytics(st_multi)
    assert an_multi["opIn"] == 100_000_000.0, f"Internal transfer leaked into opIn: {an_multi['opIn']}"
    assert an_multi["opCogs"] == 250_000.0, f"Pass-through double counted: {an_multi['opCogs']}"
    print("  [PASS] 2.2 Multi-File Dedup + 1-Day Internal Transfer + GoPay/Jago Pass-Through")

    # 2.3 Cross-Skill Interop Schema (Finance Calculator 4 Baselines)
    base = an_multi["financeCalculatorBaseline"]
    for key in ("cashRp", "cashMillion", "revMonthRp", "revMonthMillion", "gmPct", "fixedOpexRp", "oldDebtMonthRp"):
        assert key in base, f"Missing baseline key: {key}"
    print("  [PASS] 2.3 Finance Calculator JSON Handoff Schema Verified")


def round_3_cleanroom_security_and_skill() -> None:
    print("=== ROUND 3: Clean-Room Cold-Start, Security/Privacy & Skill Audit ===")
    # 3.1 Isolated stdlib subprocess CLI test (python3 -I)
    sample_a = ROOT / "examples" / "sample_b2b_3months.csv"
    sample_b = ROOT / "examples" / "sample_bsi_nominal_tipe.csv"
    cmd = [sys.executable, "-I", str(ROOT / "scripts" / "parse_statement.py"), str(sample_a), str(sample_b)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    assert data["audit"]["isPerfect"] is True
    assert data["txCount"] == 23

    # 3.2 Masked privacy mode CLI test (zero Rupiah figures exposed)
    proc_mask = subprocess.run(cmd + ["--mask"], capture_output=True, text=True, check=True)
    masked = json.loads(proc_mask.stdout)
    assert masked["masked"] is True
    assert masked["source"] == "Rekening-Tersamar"
    assert "NUSANTARA" not in proc_mask.stdout and "520000000" not in proc_mask.stdout
    print("  [PASS] 3.1 & 3.2 Isolated Cold-Start CLI (`python3 -I`) + Privacy Mask Mode")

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
    print("\nALL 3 EXTREME TEST ROUNDS PASSED FOR binova-cash-parser!")
