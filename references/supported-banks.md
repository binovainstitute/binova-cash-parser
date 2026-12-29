# Supported Indonesian Banks & E-Wallets (24+ Institutions)

This reference lists the Indonesian commercial banks, sharia banks, digital banks, e-wallets, and payment platforms automatically recognized by **Binova Cash Parser** (`scripts/parse_statement.py`), along with the statement formats and special parsing behaviors supported.

## 1. Tier-1 Commercial & BUMN Banks
| Institution | Channels / Statement Variants | Number & Column Support |
| --- | --- | --- |
| **BCA** | KlikBCA Bisnis, myBCA, e-Statement Giro/Tahapan | Split Debit/Credit, `CR`/`DB` suffix, ID/US decimals |
| **Mandiri Kopra** | Kopra by Mandiri Corporate Statement | Posting Date, Split Debit/Credit, comma/dot decimals |
| **Mandiri Livin'** | Livin' by Mandiri e-Statement | Split Debit/Credit, Ringkasan / At a Glance |
| **BNI** | BNIDirect, wondr by BNI, Taplus | Split Debit/Credit, Laporan Mutasi Rekening |
| **BRI** | BRImo, QLola Corporate | Split Debit/Credit, `Nominal + Tipe (D/K)` |
| **BTN** | Bale by BTN, Giro BTN | Split Debit/Credit, `Nominal + Tipe` |

## 2. Sharia Banks (Bank Syariah)
| Institution | Channels / Statement Variants | Number & Column Support |
| --- | --- | --- |
| **BSI** | BYOND by BSI, BSI Mobile, BSI Net | Split Debit/Credit, `Nominal + Tipe (D/K)` |
| **BSN** | Bank Syariah Nasional (BSN Syariah) | Split Debit/Credit, `Nominal + Tipe` |
| **Bank Muamalat** | Muamalat DIN / Corporate | Split Debit/Credit, `Nominal + Tipe` |

## 3. Private & Regional Commercial Banks
| Institution | Channels / Statement Variants |
| --- | --- |
| **CIMB Niaga** | OCTO Mobile, OCTO Clicks, BizChannel |
| **PermataBank** | PermataMobile X, PermataNet |
| **OCBC** | OCBC mobile, OCBC Velocity |
| **Danamon** | D-Bank PRO |
| **Bank Mega** | M-Smile |
| **Panin Bank** | Panin Internet Banking |
| **Maybank** | M2U ID App / Web |

## 4. Digital Banks (Bank Digital)
| Institution | Channels / Statement Variants | Special Handling |
| --- | --- | --- |
| **Bank Jago** | Pocket Transactions History | GoPay/Jago pass-through deduplication |
| **SeaBank** | SeaBank e-Statement | Split or signed amount |
| **Blu by BCA** | PT Bank Digital BCA e-Statement | Signed / Split Debit/Credit |
| **Jenius** | PT Bank SMBC Indonesia (formerly BTPN) | Signed / Split Debit/Credit |
| **Superbank** | PT Super Bank Indonesia | Signed / Split Debit/Credit |
| **Bank Neo (BNC)** | neobank e-Statement | Signed / Split Debit/Credit |
| **Krom Bank** | PT Krom Bank Indonesia | Signed / Split Debit/Credit |
| **Allo Bank** | PT Allo Bank Indonesia | Signed / Split Debit/Credit |

## 5. E-Wallets, Aggregators & Merchant Portals
| Platform | Statement Variants | Special Handling |
| --- | --- | --- |
| **GoPay / GoBiz** | GoPay e-Statement, GoBiz Settlement | GoPay-Jago pass-through & Flip fee netting |
| **ShopeePay / Shopee Seller** | PT AirPay International / Seller Balance | Signed / Split Debit/Credit |
| **DANA / DANA Bisnis** | PT Espay Debit Indonesia Koe | Signed / Split Debit/Credit |
| **OVO** | PT Visionet Internasional (OVO Cash) | Signed / Split Debit/Credit |
| **LinkAja** | PT Fintek Karya Nusantara | Signed / Split Debit/Credit |
| **Flip** | Flip Transfer History | Same-day Flip pass-through netting |
| **GrabMerchant** | GrabFood / GrabMerchant Payouts | Signed / Split Debit/Credit |

## 6. Adaptive Fallback for Other Banks
Any Indonesian bank, BPD (Bank Pembangunan Daerah), koperasi, or international bank CSV/TSV export that is not explicitly listed above is still parsed via the **Adaptive Header & Column Engine** (`Bank / E-Wallet Umum`), supporting:
- Delimiters: comma (`,`), semicolon (`;`), tab (`\t`), or pipe (`|`).
- Number formats: Indonesian (`1.250.000,50`), US (`1,250,000.50`), accounting negatives (`(500.000)`), trailing minus (`500000-`), `Rp`/`IDR` prefixes, and `DB`/`CR` suffixes.
- Date formats: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD/MM`, and Indonesian/English month names (`12 Mei 2026`, `12 Agu 2026`, `12 Oct 2026`).
- Column layouts: separate `Debit` and `Kredit` columns, single signed `Mutasi` / `Amount` column, or paired `Nominal` + `Tipe` (`D`/`K`, `DB`/`CR`, `Masuk`/`Keluar`).
