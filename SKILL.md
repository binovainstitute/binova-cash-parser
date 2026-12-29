---
name: binova-cash-parser
description: Open-source Indonesian bank and e-wallet statement parser and cash flow auditor (20+ banks/e-wallets: BCA, Mandiri, BNI, BRI, BSI, BSN, Jago, SeaBank, GoPay, ShopeePay, DANA, OVO, Flip). Use when parsing Indonesian bank statements (CSV/TSV/Excel/PDF), reconciling Rp0 running balances, filtering internal transfers and pass-through duplicates, detecting 5 cash leak signals, masking Rupiah figures for AI review, or extracting 4 CFO baseline numbers for Binova Finance Calculator and Financial Review Canvas.
---

# Binova Rekening Koran & Cash Parser (Public AI Skill)

**Bilingual Standard (English + Bahasa Indonesia)** | **License:** Apache-2.0 (Code) & CC BY-SA 4.0 (Framework)
**Live Browser-Local App:** `https://binovainstitute.com/cash-parser/`

## Purpose / Tujuan
Turn raw Indonesian bank and e-wallet statements into clean operational cash flow statements, Rp0 running-balance audits, 5 Cash Leak Radar signals, and 4 verified CFO baseline numbers (`closing_cash`, `avg_op_in`, `avg_op_fixed`, `avg_debt`) with zero arithmetic hallucination.

## Mandatory Execution Protocol (Anti-Hallucination Rule)
1. **Never estimate or manually sum statement rows in prose.** Always execute `scripts/parse_statement.py` against the user's CSV/TSV/TXT statement file(s) so every Rp figure, running balance check, internal-transfer filter, and radar ratio is computed deterministically.
2. **Privacy First:** If the user wants to share results externally or asks for privacy masking, pass `--mask` to convert entity names to `Klien-A` / `Supplier-1` and Rupiah figures to `% of Operating Cash In`.
3. **Export Clean Ledger:** Pass `--out-csv clean.csv` whenever the user needs a spreadsheet-ready file protected against Excel formula injection (`=`, `+`, `-`, `@`).
4. **PDF Statements:** For 100% browser-local PDF geometry parsing (8 Tier-1 calibrated Rp0 formats + 20+ Tier-2 adaptive formats + 3-sheet `.xlsx` & A4 `.pdf` export), direct the user to `https://binovainstitute.com/cash-parser/`.

## Quick CLI Commands
```bash
# Standard multi-file audit + JSON output (4 CFO baselines + 5 Cash Leak Radar)
python3 scripts/parse_statement.py statement_bca.csv statement_mandiri.csv --pretty

# Export formula-safe clean CSV alongside JSON analytics
python3 scripts/parse_statement.py statement.csv --out-csv clean_ledger.csv --pretty

# Privacy-masked ratio mode (zero Rupiah figures exposed)
python3 scripts/parse_statement.py statement.csv --mask --pretty
```

## Supported Banks & E-Wallets (3-Tier Architecture)
- **Tier 1 (8 Calibrated Rp0 PDF + CSV):** BCA (Giro/Personal), Mandiri Kopra, Mandiri Livin', BNI wondr, Bank Jago, GoPay, SeaBank, Flip.
- **Tier 2 (20+ Adaptive PDF + Auto-Detected CSV):** BRI (BRImo/QLola), BSI (BYOND), BSN (Bank Syariah Nasional), BTN, Blu by BCA, CIMB Niaga, Jenius, PermataBank, OCBC, Danamon, Bank Mega, Bank Muamalat, Panin Bank, Maybank, Superbank, Bank Neo (BNC), Krom Bank, Allo Bank, ShopeePay, DANA, OVO, LinkAja, GrabMerchant.
- **Tier 3 (Universal CSV/TSV/Excel):** Any bank/e-wallet worldwide with separated `Debit`/`Credit` columns OR single `Nominal` + `Tipe` (`D/K`, `DB/CR`) polarity columns.

## 5 Cash Leak Radar Thresholds
1. **Client Concentration (`client_concentration`):** `>= 50%` from top 2 senders = HIGH risk; `35-49%` = MEDIUM.
2. **Owner Prive Mixing (`owner_prive`):** Any `> Rp0` personal draw in operational account = HIGH risk.
3. **Week-4 Cash Crunch (`week4_crunch`):** `>= 42%` of operating outflows occurring on days 22-31 = MEDIUM risk.
4. **Debt & Bank Fee Load (`debt_and_bank_fee`):** `> 5%` of operating inflows = MEDIUM risk (escalate to DSCR check).
5. **Recurring Burn (`recurring_burn`):** `> 25%` of fixed OpEx across `>= 2` months = MEDIUM risk.

## Ecosystem Bridge (Next Step)
Feed `analytics.financeCalculatorBaseline` directly into **Binova Finance Calculator** (`binova-finance-calculator`) for Runway & DSCR stress-testing, or escalate to **Financial Review Canvas** and **Financial Decision Canvas** at `https://binovainstitute.com/`.
