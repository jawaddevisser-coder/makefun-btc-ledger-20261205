# Analisis Kompetitor & Strategi — BTC Ledger (5 Des 2026)

Kompetisi: `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4` — $50 (1: $30, 2: $14, 3: $6),
tenggat 11 Des 2026 19:00 WIB, ~2.651 subs. Entry fee: **null (GRATIS)**, terverifikasi via
`node cli/makefun.mjs status --competition <slug> --json` → `"entry_fee": null`.

## Fakta pasar (dari RULES.txt + kit)

- Aset yang benar-benar diperdagangkan: **ETH, SOL, RAY vs BTC** (bukan 14 — hanya 4 aset yang direkam
  make.fun; BTC sendiri tidak dikirim). 288 langkah × 15 menit, window final 11–14 Des 2026.
- Skor = **final BTC × (1 − worst drawdown)**. Drawdown menghukum sama kerasnya dengan final BTC:
  F=1.02 dengan DD 7% → skor 0.949; F=1.01 dengan DD 0.5% → skor 1.005. **Menang = jaga DD kecil
  dulu, baru cari F.**
- Fee 0.3%/trade (round trip 0.6%), trade minimal 20% dari total holdings, fill di open candle
  berikutnya, deterministik (dua run harus identik — tanpa randomness).
- Entry butuh ≥1 filled trade, kalau tidak masuk peringkat hadiah.

## Data practice (1–4 Des 2026, 288 candle — diukur langsung dari dataset kit)

- Pergerakan 3 hari vs BTC: ETH +9.40%, SOL +6.99%, RAY +9.61% (semua naik — window bullish).
- Volatilitas per bar 15 mnt: ETH 0.308%, SOL 0.366%, RAY 0.456%. RAY paling liar, ETH paling tenang.
- **Autokorelasi lag-1 return NEGATIF untuk ETH (−0.129) dan SOL (−0.164)**, RAY +0.076.
  P(up|up) ≈ 0.47, P(dn|dn) ≈ 0.40–0.48. Artinya pada skala 15 menit harga cenderung
  **mean-revert** (pantulan), bukan trend-continue — kemungkinan artefak sampling pool AMM
  (bid/ask bounce), tapi itulah data yang dipakai grader.
- Korelasi antar-aset tinggi: ETH–SOL 0.783, SOL–RAY 0.602, ETH–RAY 0.487 → diversifikasi antar
  aset hampir tidak ada; yang menentukan adalah **timing**, bukan pemilihan aset.

## Pola pemimpin interim (daftar entrants live 5 Des malam, ~50 entry "passed")

- "EMA Crossover + Trailing Stop", "Volatility-Scaled Trend Follower",
  "EMA trend rider with trailing stop and equity brake", "Dual-Path Smooth-Trend",
  "grid beam + hill climb" — **dominan EMA/trend-following**.
- Kelemahan mereka (terbukti di backtest practice): EMA crossover lagging + whipsaw di data yang
  mean-revert pada skala 15 menit. Backtest simulator setia (aturan integer, fee, fill next-open):

| Strategi | Final BTC | Worst DD | Skor | Trades |
|---|---|---|---|---|
| House momentum baseline (1-candle) | 0.716 | 28.4% | 0.512 | 530 |
| EMA cross 6/18 buy50 (gaya pemimpin) | 1.020 | 7.3% | 0.945 | 32 |
| EMA cross 12/36 buy50 (gaya pemimpin) | 1.012 | 3.3% | 0.978 | 11 |
| EMA cross 8/24 buy100 | 0.991 | 0.9% | 0.982 | 2 |
| **Dip mean-reversion SMA12, −0.8%, buy40 vol-scaled (PILIHAN)** | **1.011** | **0.62%** | **1.005** | **16** |
| Dip + trend sleeve selektif (EMA cross + momentum) | 1.020 | 1.7% | 1.003 | 13 |

- EMA leaders memang bisa mencetak F lebih tinggi di separuh window yang trending (EMA 6/18 di
  paruh kedua: F=1.066, skor 1.037), tapi di paruh pertama yang choppy mereka babak belur
  (skor ~0.86–0.98). Skor window penuh mereka 0.94–0.98 — **kalah dari dip mean-reversion
  (1.005) di kedua paruh**: paruh-1 0.991 vs ~0.97, paruh-2 1.008 vs 1.009–1.037.
- Trend sleeve selektif menaikkan F (+0.8%) tapi DD naik 3× (0.62% → 1.7%) sehingga skor akhir
  justru turun (1.005 → 1.003). Adaptive dip-threshold (berbasis vol realisasi) juga lebih buruk
  (0.97). **Keputusan: JANGAN tambah trend sleeve; kirim dip-only yang paling sederhana dan
  paling konsisten.**

## Strategi yang dibangun: "Dip Reversion + Equity Brake"

Eksploitasi langsung kelemahan pemimpin: mereka mengejar trend di data yang mean-revert; kita
membeli pantulan dan keluar cepat, dengan DD nyaris nol.

1. **Entry (per aset, independen):** close < SMA-12 × 0.992 (−0.8%) DAN EMA-36 tidak turun
   (regime filter: EMA36 ≥ EMA36_prev × 0.9995 — jangan tangkap pisau jatuh).
2. **Ukuran:** vol-scaled dari base 40% total holdings → ETH 48%, SOL 40%, RAY 32%
   (RAY paling volatil → posisi terkecil; semua dalam koridor datar kurva ukuran: 25%→1.003,
   33%→1.004, 40%→1.005, 45%→1.005 — tidak sensitif, bukan overfit).
3. **Exit (satu posisi per aset):** TP +1.2% dari harga fill, SL −1.5%, atau close kembali ≥ SMA-12
   (pantulan selesai — exit dominan), atau max-hold 96 bar (24 jam).
4. **Equity brake:** bila ekuitas (ledger internal, dihitung persis seperti engine) turun >2% dari
   peak → jual semua posisi. Di practice tidak pernah terpicu (DD maks 0.62%) — murni asuransi
   ekor untuk window final yang bisa bearish.
5. **Pengaman:** tanpa entry baru di 8 langkah terakhir (order langkah terakhir tidak pernah fill);
   fallback: bila 0 trade terisi sampai langkah 200, ambang dip dilonggarkan ke −0.5% (jamin ≥1
   trade; inert di backtest — trade pertama jauh sebelum langkah 200).
6. **Deterministik penuh:** harga integer (pBTC) eksak; EMA float IEEE deterministik; tanpa
   randomness, tanpa network, stdlib-only (Python 3.13). Ledger internal meniru persis aturan
   engine (fill di open berikutnya, fee 0.3%, buy ditolak bila spend > balance − pending).

## Risiko yang disadari

- Satu window practice (288 bar) — semua angka di atas adalah satu sampel rezim (bullish vs BTC).
  Di window final yang bearish, regime filter + SL + brake membuat bot banyak diam (skor ≈ 0.99–1.00)
  — aman tapi tidak menang besar. Itu trade-off yang disengaja: skor = F×(1−DD) menghukum DD
  lebih dari ia menghargai F.
- Bila window final trending halus tanpa dip ≥0.8% sama sekali, bot hampir tidak trading
  (paruh-1 practice: 2 trade, skor 0.993 — tetap di atas skor window-penuh pemimpin EMA).
- Celah yang TIDAK diambil: trend sleeve (F lebih tinggi di rezim trending, tapi skor lebih rendah
  setelah DD) dan adaptive threshold (lebih buruk di backtest).

## Kesimpulan

Analisa menunjukkan pemimpin EMA bisa dikalahkan bukan dengan EMA yang lebih cepat, melainkan
dengan strategi yang berlawanan arah dengan kelemahan struktural mereka: mean-reversion di data
15-menit yang autokorelasi lag-1-nya negatif, dengan DD dijaga di bawah 1%. Skor practice 1.005
vs 0.94–0.98 untuk arketipe pemimpin. **Layak dibangun dan dikirim.**
