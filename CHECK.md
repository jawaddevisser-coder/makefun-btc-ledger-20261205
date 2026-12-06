# CHECK.md — BTC Ledger build (5 Des 2026)

Kompetisi: `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4` — $50 (1: $30),
tenggat 11 Des 2026 19:00 WIB. Entry fee terverifikasi **null = GRATIS**
(`status --competition --json` → `"entry_fee": null`).

## Strategi: "Dip Reversion + Equity Brake" (lihat ANALYSIS.md + STRATEGY.md)

- Beli dip >0.8% di bawah SMA-12 saat EMA-36 tidak turun; ukuran vol-scaled
  ETH 48% / SOL 40% / RAY 32% dari total holdings.
- Keluar: TP +1.2%, SL −1.5%, close kembali ≥ SMA-12, max-hold 96 bar.
- Equity brake −2% dari peak (asuransi ekor; tidak terpicu di practice).
- Deterministik penuh, stdlib-only Python 3.13, ledger internal meniru persis
  aturan engine (fill next-open, fee 0.3%).

## Verifikasi lokal — kit grade-local (resmi, driver process, Python 3.13.18)

Perintah:
`node cli/makefun.mjs grade-local --kit . --bot ~/workspace/makefun-micro/btc-ledger-20261205 --driver process --worktree`
(dari kit dir; Python 3.13 dipasang dari python-build-standalone ke /tmp/py313,
symlink di /usr/local/bin/python3.13 — catatan: /tmp dan /usr/local/bin
ephemeral, koordinator perlu memasang ulang bila grade diulang setelah restart.
Docker tidak tersedia di VM ini, jadi driver docker tidak bisa dipakai.)

| Metrik | Hasil |
|---|---|
| Status | finished |
| **Score** | **1.005060222462 BTC (1005060222462 pBTC)** |
| Final BTC | 1.011355981387 BTC |
| Worst drawdown | 0.6225% (6225 millionths) |
| Trades | 16 (ETH 2, SOL 4, RAY 10) — bar ≥1 trade: **met** |
| Decisions rejected | 0 dari 864 |
| Determinisme | L1 regrade reproduced byte for byte (dua eksekusi identik) |
| Backtest independen (simulator setia) | F=1.0114, DD=0.62%, skor=1.0051 — cocok |

Pembanding di data practice yang sama: arketipe pemimpin EMA 0.945–0.978,
house momentum baseline 0.512.

Catatan grade: `eligible ranked yes, prize no (no_transcripts, cost_unpriced)` —
wajar pada tahap build; transcripts + bundle adalah kerja pipeline/koordinator.
`result_sha256` tidak akan sama dengan server karena Node lokal v24.22.1 vs
server v26.13.1 (hanya memengaruhi hash, bukan skor).

## File entry (~/workspace/makefun-micro/btc-ledger-20261205/)

- `main.py` (252 baris) — bot, Python 3.13 stdlib-only.
- `STRATEGY.md` — cara bot memutuskan (wajib kit).
- `ANALYSIS.md` — analisa kompetitor + backtest.
- `README.md` — 3 live badge make.fun (competition, rank, reward) + link bounty.
- `LICENSE` — MIT, baris pertama `SPDX-License-Identifier: MIT`.
- `.makefun/owner.json` — `{"wallet":"9RczDY3e7sV6YEusSVXdZwgVMAfCP1wSFXiP9ZXqVegv"}`.
- Tidak ada `freshness.json` (kerja pipeline).

## Judul submit yang diusulkan

**"Dip Reversion + Equity Brake"** (alternatif: "Mean-Reversion Dip Buyer with Equity Brake")

## Yang TIDAK dilakukan (kerja koordinator + parent)

Upload GitHub, bundle transcripts, freshness, submit, check. Repo tujuan:
`makefun-btc-ledger-20261205`.
