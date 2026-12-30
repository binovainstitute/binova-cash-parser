# Binova Cash Parser (Analis & Kalkulator Rekening Koran)

**Open-Source Indonesian Bank & E-Wallet Statement Parser + Public AI Skill**
*By [Binova Institute](https://binovainstitute.com/) (PT Inovasi Berdampak Besar)*

[![License: Apache 2.0](https://img.shields.io/badge/Code_License-Apache_2.0-blue.svg)](LICENSE)
[![License: CC BY-SA 4.0](https://img.shields.io/badge/Framework_License-CC_BY--SA_4.0-lightgrey.svg)](LICENSE-CONTENT)
[![Live Web App](https://img.shields.io/badge/Live_App-binovainstitute.com%2Fcash--parser-059669.svg)](https://binovainstitute.com/cash-parser/)

---

## English Overview

**Binova Cash Parser (Analis & Kalkulator Rekening Koran)** transforms raw Indonesian bank and e-wallet statements (PDF, CSV, TSV, Excel) into audited operational cash flow summaries, 5 Cash Leak Radar signals, and 4 CFO baseline numbers ready for **Binova Finance Calculator**, **Financial Review Canvas**, and **Financial Decision Canvas**.

- **100% Local & Private:** Zero server uploads, zero external telemetry, zero PII sent off-device.
- **Zero-Dependency Python CLI:** `scripts/parse_statement.py` runs on pure Python 3 standard library (`python3 -I`) with deterministic Rp0 running-balance reconciliation.
- **3-Tier Indonesian Bank Coverage (20+ Banks & E-Wallets):**
  - **Tier 1 (8 Calibrated Rp0 PDF + CSV):** BCA (Giro/Personal), Mandiri Kopra, Mandiri Livin', BNI wondr, Bank Jago, GoPay, SeaBank, Flip.
  - **Tier 2 (20+ Adaptive PDF + Auto-Detected CSV):** BRI (BRImo/QLola), BSI (BYOND), BSN (Bank Syariah Nasional), BTN, Blu by BCA, CIMB Niaga, Jenius, PermataBank, OCBC, Danamon, Bank Mega, Bank Muamalat, Panin Bank, Maybank, Superbank, Bank Neo (BNC), Krom Bank, Allo Bank, ShopeePay, DANA, OVO, LinkAja, GrabMerchant.
  - **Tier 3 (Universal CSV/TSV/Excel):** Supports both separated `Debit`/`Credit` columns and single `Nominal` + `Tipe` (`D/K`, `DB/CR`) columns.
- **Built-in Protections:** Multi-file duplicate removal, 1-day internal transfer netting, GoPay/Flip pass-through deduplication, anti-formula-injection CSV export, and `--mask` privacy mode for AI reviews.

## Ringkasan Bahasa Indonesia

**Analis & Kalkulator Rekening Koran (Binova Cash Parser)** mengubah mutasi rekening bank dan dompet digital Indonesia (PDF, CSV, TSV, Excel) menjadi laporan arus kas operasional bersih, audit saldo berjalan Rp0, 5 sinyal kebocoran kas, dan 4 angka dasar CFO secara **100% lokal di perangkat Anda**.

- Gunakan langsung di browser tanpa instalasi: **[binovainstitute.com/cash-parser/](https://binovainstitute.com/cash-parser/)** (mendukung unduh **CSV**, **Excel .xlsx 3-sheet**, dan **PDF A4** langsung).
- Pasang sebagai **Public AI Skill** (`SKILL.md`) di Gemini Skills, Claude Skills, Cursor, atau Codex agar AI selalu menghitung mutasi bank lewat skrip deterministik tanpa halusinasi angka.

## Quick Start (CLI)

```bash
# Run deterministic audit on synthetic 3-month sample
python3 scripts/parse_statement.py examples/sample_b2b_3months.csv --pretty

# Export formula-safe clean CSV
python3 scripts/parse_statement.py examples/sample_b2b_3months.csv --out-csv clean.csv

# Privacy-masked ratio output (zero Rupiah figures exposed)
python3 scripts/parse_statement.py examples/sample_b2b_3months.csv --mask --pretty

# Run 3-Round Extreme Test Suite
python3 tests/extreme_test_suite.py
```

## Ecosystem Integration

Feed `analytics.financeCalculatorBaseline` directly into:
- **[Binova Finance Calculator](https://github.com/binovainstitute/binova-finance-calculator)** (Runway, DSCR, Pricing, CCC, LER, Expansion Payback)
- **[Financial Review Canvas](https://github.com/binovainstitute/financial-review-canvas)** (Full P&L, Balance Sheet & Cash Flow Audit)
- **[Financial Decision Canvas](https://github.com/binovainstitute/financial-decision-canvas)** (5-Gate Boardroom Decision Discipline)

For private boardroom cash flow clinics under NDA (Indonesian mid-market companies Rp5B-Rp50B+), visit **[binovainstitute.com/boardroom-pack/](https://binovainstitute.com/boardroom-pack/)**.

## Dual License

- **Code (`scripts/`, `tests/`):** Apache License 2.0 ([LICENSE](LICENSE))
- **Framework, Skill & Documentation (`SKILL.md`, `references/`, `README.md`):** Creative Commons Attribution-ShareAlike 4.0 International ([LICENSE-CONTENT](LICENSE-CONTENT))

## Binova Open-Source Ecosystem / Ekosistem Open-Source Binova

- [binova-cash-parser](https://github.com/binovainstitute/binova-cash-parser): Indonesian bank statement CSV/TSV parser & cashflow reconciler ([Web Tool](https://binovainstitute.com/cash-parser/))
- [binova-finance-calculator](https://github.com/binovainstitute/binova-finance-calculator): 6-module deterministic CFO finance calculator ([Web Tool](https://binovainstitute.com/finance-calculator/))
- [binova-geo-radar](https://github.com/binovainstitute/binova-geo-radar): 6-factor empirical GEO/AEO & blind AI visibility engine ([Web Tool](https://binovainstitute.com/geo-radar/))
- [financial-decision-canvas](https://github.com/binovainstitute/financial-decision-canvas): **Financial Decision Canvas** (5 Gates capital & business decision framework)
- [financial-review-canvas](https://github.com/binovainstitute/financial-review-canvas): **Financial Review Canvas** (trailing financial statement diagnostic)
- [business-simulator](https://github.com/binovainstitute/business-simulator): Monte Carlo & synthetic customer business simulator
- [Binova Boardroom Pack](https://binovainstitute.com/boardroom-pack/): Complete executive framework & tool suite
