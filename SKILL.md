---
name: binova-cash-parser
description: Open-source Indonesian bank and e-wallet statement parser and cash flow auditor (24+ banks/e-wallets: BCA, Mandiri, BNI, BRI, BSI, BSN, Jago, SeaBank, GoPay, ShopeePay, DANA, OVO, Flip). Use when parsing Indonesian bank statements (CSV/TSV/TXT/PDF/Excel), reconciling Rp0 running balances, filtering internal transfers and pass-through duplicates, detecting 5 cash leak signals, masking Rupiah figures for AI review, or extracting 4 CFO baseline numbers for Binova Finance Calculator and Financial Review Canvas.
---

# Binova Rekening Koran & Cash Parser (Public AI Skill)

**Bilingual Standard (English + Bahasa Indonesia)** | **Version:** `1.1.0` | **License:** Apache-2.0 (Code) & CC BY-SA 4.0 (Framework)
**Live Browser-Local App:** `https://binovainstitute.com/cash-parser/`

## Purpose / Tujuan
Turn raw Indonesian bank and e-wallet statements into clean operational cash flow statements, Rp0 running-balance audits, 5 Cash Leak Radar signals, and 4 verified CFO baseline numbers (`closing_cash`, `avg_op_in`, `avg_op_fixed`, `avg_debt`) with zero arithmetic hallucination.

## Mandatory Execution Protocol (Anti-Hallucination Rule)
1. **Never estimate or manually sum statement rows in prose.** Always execute `scripts/parse_statement.py` against the user's CSV/TSV/TXT statement file(s) so every Rp figure, running balance check, internal-transfer filter, and radar ratio is computed deterministically.
2. **Privacy First (`--mask`):** If the user wants to share results externally or asks for privacy masking, pass `--mask` to convert entity names to `Klien-A` / `Supplier-1`, include masked radar flags (`radarMasked`), and express cash flows as `% of Operating Cash In` (zero raw Rupiah figures exposed, including when operating inflow is Rp0). Note: `--mask` cannot be combined with `--out-csv` (returns exit code `2`) so unmasked PII is never written to disk accidentally.
3. **Export Clean Ledger (`--out-csv`):** Pass `--out-csv clean.csv` whenever the user needs a spreadsheet-ready file protected against Excel/DDE formula injection (`=`, `+`, `-`, `@`, `|`, tabs, and leading-space/BOM bypasses).
4. **PDF & Binary Excel (`.xlsx` / `.xls`) Statements:** The zero-dependency Python CLI (`scripts/parse_statement.py`) parses UTF-8 CSV/TSV/pipe-delimited text files only (passing `.pdf`, `.xlsx`, or `.xls` directly returns exit code `3`). When a user uploads a PDF or Excel workbook, either export the sheet to CSV first or direct them to the 100% browser-local parser at `https://binovainstitute.com/cash-parser/` (supports 8 Tier-1 calibrated Rp0 PDF formats, 20+ Tier-2 adaptive PDF formats, Excel `.xlsx` input, and direct CSV, 3-sheet `.xlsx`, and A4 `.pdf` downloads).

## Quick CLI Commands
```bash
# Standard multi-file audit + JSON output (4 CFO baselines + 5 Cash Leak Radar)
python3 scripts/parse_statement.py statement_bca.csv statement_mandiri.csv --pretty

# Export formula-safe clean CSV alongside JSON analytics
python3 scripts/parse_statement.py statement.csv --out-csv clean_ledger.csv --pretty

# Privacy-masked ratio mode (zero Rupiah figures exposed + radarMasked flags)
python3 scripts/parse_statement.py statement.csv --mask --pretty
```

## Supported Banks & E-Wallets (3-Tier Architecture)
- **Tier 1 (8 Calibrated Rp0 PDF + CSV):** BCA (Giro/Personal), Mandiri Kopra, Mandiri Livin', BNI wondr, Bank Jago, GoPay, SeaBank, Flip.
- **Tier 2 (23 Adaptive PDF + Auto-Detected CSV):** BRI (BRImo/QLola), BSI (BYOND), BSN (Bank Syariah Nasional), BTN, Blu by BCA, CIMB Niaga, Jenius, PermataBank, OCBC, Danamon, Bank Mega, Bank Muamalat, Panin Bank, Maybank, Superbank, Bank Neo (BNC), Krom Bank, Allo Bank, ShopeePay, DANA, OVO, LinkAja, GrabMerchant.
- **Tier 3 (Universal CSV/TSV/Pipe):** Any bank/e-wallet worldwide with separated `Debit`/`Credit` columns OR single `Nominal` + `Tipe` (`D`/`K`, `DB`/`DR`/`CR` where `K`/`CR` = inflow and `D`/`DB`/`DR` = outflow).

## 5 Cash Leak Radar Thresholds
1. **Client Concentration (`client_concentration`):** `>= 50%` from top 2 senders = HIGH risk; `35-49%` = MEDIUM.
2. **Owner Prive Mixing (`owner_prive`):** Any `> Rp0` personal draw in operational account = HIGH risk.
3. **Week-4 Cash Crunch (`week4_crunch`):** `>= 42%` of operating outflows occurring on days 22-31 = MEDIUM risk.
4. **Debt & Bank Fee Load (`debt_and_bank_fee`):** `> 5%` of operating inflows = MEDIUM risk (escalate to DSCR check).
5. **Recurring Burn (`recurring_burn`):** `> 25%` of fixed OpEx across `>= 2` distinct months = MEDIUM risk.

## Ecosystem Bridge (Next Step)
Feed `analytics.financeCalculatorBaseline` directly into **Binova Finance Calculator** (`binova-finance-calculator`) for Runway & DSCR stress-testing, or escalate to **Financial Review Canvas** and **Financial Decision Canvas** at `https://binovainstitute.com/`.
