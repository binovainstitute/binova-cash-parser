# AGENTS.md

Instructions for AI coding agents and autonomous assistants working with **Binova Cash Parser**.

## Project Overview
- **Owner:** Binova Institute (PT Inovasi Berdampak Besar)
- **Web Page:** https://binovainstitute.com/cash-parser/
- **Skill Entrypoint:** `SKILL.md`
- **Design Standard:** Zero external dependencies (Python 3 stdlib only), local-first privacy, deterministic bank statement categorization.

## Verification Rules
1. Never introduce third-party pip or npm dependencies into `scripts/`.
2. Never send or log sensitive bank account numbers, NPWP, or raw transaction PII to external endpoints.
3. Run the automated test suite in `tests/` after any parser rule update.
4. Preserve `LICENSE` (Apache-2.0), `LICENSE-DOCS` (CC BY-SA 4.0), and `NOTICE` attribution to Binova Institute.
