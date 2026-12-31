kandas-pada/
============

The pada pāṭha of the Taittirīya Saṃhitā.

- **`TaittiriyaSamhita-pada.tsv`** is the store: one line per pañcāśat, in Saṃhitā order. Make every
  correction here.
- **`TaittiriyaSamhita-Pada-K-P.tex`** (`1-1` … `7-5`) are generated from it, one file per praśna, for
  other documents to `\input`. Do not edit them. After changing the TSV, run
  `python3 pada/make_prashnas.py` (`--check` only reports files that are out of date).

The praśna files use the same commands as `kandas/TaittiriyaSamhita-K-P.tex` (`\chapt`, `\sect`, `\dnsub`,
`%K.P.A.N`, `~(n)\ip`, `\anuvakamend`), so a book that can take those can take these. Words are written
as in the Rudra pada pāṭha: `।` after each pada, `॥` where a ṛk or sentence ends, `-` between the members
of a compound.
