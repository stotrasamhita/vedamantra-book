# Pada-pāṭha → Saṃhitā: plan

Goal: a **clean, validated pada-pāṭha** for the whole Taittirīya Saṃhitā, proven
correct by a rule-based generator that turns each pada panchāśat back into
saṃhitā text which matches the existing `kandas/` saṃhitā exactly (the "gold").
Then typeset a Saṃhitā + Pada book from it.

Direction: **pada → saṃhitā** (deterministic: sandhi + accent rules) is the
validator. Saṃhitā → pada (splitting) is ambiguous; we only need it as an
optional *suggestion* tool when fixing broken pada rows.

---

## 1. What we have (survey, 2026-12-03)

### `kandas-pada/pada-pAtha.tsv` (original; now untracked — the tracked source is `kandas-pada/TaittiriyaSamhita-pada.tsv`: TS order, one line per panchāśat, `TS` id first column, duplicates dropped, text verbatim)
- 2,235 data rows, 6 columns: `pada text | SequenceNo | SequenceNo (Arsheya) | kāṇḍa (ārṣeya) | viṣaya | date`.
- `SequenceNo` = `6.KK.PP.AA.NN` → TS `K.P.A.N` (leading `6` is a collection id).
- Rows are in **Ārṣeya order** (prājāpatya 233, saumya 459, āgneya 621, vaiśvadeva 922).
- Covers **all 2,198 panchāśats** of the saṃhitā; no gaps.
- **37 exact duplicate rows** (TS 2.1.5.1–2.1.11.6) — safe to drop.
- Row text: `1A । पद । पद । … 2B । … ।। [n]`
  - `।` separates padas; `1`, `2`, `1A`, `12K`… are vākya markers (letter suffix only in some rows — inconsistent).
  - Trailing `[n]` = panchāśat serial (matches `~(n)` in saṃhitā).

### Pada notation seen (needs to be modelled, not stripped blindly)
| Pattern | Example | Meaning |
|---|---|---|
| plain pada | `दे॒वः` | one word, own accent |
| `X इति A-B` | `उ॒पा॒यव॒ इत्यु॑प-आ॒यवः॑` | compound: full form, then iti + avagraha-split. Saṃhitā uses the full form `उ॒पा॒यवः॑` (first part, *before* iti-sandhi) |
| `Xइति` | `प्रेति॑`, `एति॑`, `परीति॑`, `उदिति॑`, `समिति॑` | upasarga/pragṛhya with iti — must recover base (`प्र`, `आ`, `परि`, `उत्`, `सम्`) |
| `X इति` | `हो इति॑`, dual -ī/-ū/-e | pragṛhya (no sandhi in saṃhitā) |
| pluta | `छि॒न॒त्ती(३)`, `उप॑हू॒ताँ(4)` | pluta; `(4)` ascii digit inconsistency |
| final virāma marker | `अ॒र्प॒य॒तु॒`, `औ॒र्णो॒त्॒` | `॒` after virāma on unaccented finals |

### Encoding problems in the pada (cleanup list)
| Issue | Count | Fix |
|---|---|---|
| `ऱ` (U+0931 RRA) for repha | 533 | → `र` |
| `र्,ह` / `ल्,श` comma hack (break conjunct) | 203 | → plain conjunct (rendering is LaTeX's job, cf. saṃhitā `र्\mbox{}ह`) |
| Private-use chars U+F204 (56), U+F192 (1) | 57 | U+F204 looks like a lost anusvāra/ꣳ in `स॒॒स्थाप्य` — inspect each |
| Nukta on vowels `पि॒तृ़न्`, `षो़ड॒शि` | 21 | remove |
| ZWNJ | 1 | remove |
| `(4)` ASCII vs `(३)` | few | normalize pluta notation |
| Doubled anudātta `स॒॒` | few | collapse |
| Inconsistent vākya labels `1A` vs `1` | — | normalize to number only (keep in structured data) |

### `kandas/TaittiriyaSamhita-K-P.tex` (gold)
- 2,199 `%K.P.A.N` markers (one stray `%3.1.1.0`).
- LaTeX noise to normalize away for comparison: `\-` (5,553), `\mbox{}` (714), `~(n)`, `\ip`, `\anuvakamend[…]` (daśinī — not in pada), `॥`, `।`.
- Uses `ऽ` avagraha, `᳚` dīrgha-svarita, `ꣳ`/`ꣴ`, anusvāra — none of which appear in pada (expected; they arise from sandhi/accent rules).

---

## 2. Architecture

New folder `pada/` (tools) alongside `kandas-pada/` (data). Python 3, no heavy deps.

```
pada/
  normalize.py      # unicode + encoding cleanup (both pada and saṃhitā)
  parse_pada.py     # TSV -> structured JSON (panchāśat -> vākyas -> padas)
  extract_samhita.py# kandas/*.tex -> plain gold text per panchāśat
  akshara.py        # syllabifier + accent model (U / A / S / pracaya)
  sandhi.py         # ordered, named rules: pada sequence -> saṃhitā string
  accent.py         # word accents -> saṃhitā accent marks (Taittirīya convention)
  validate.py       # run all 2,198, diff, classify, report
  rules.md          # human-readable rule catalogue (grows as we go)
kandas-pada/
  TaittiriyaSamhita-pada.tsv  # source: TS order, verbatim pada text (from untracked pada-pAtha.tsv)
  pada-clean.json/tsv   # generated: original + corrections + normalization
  report/               # per-panchāśat diffs, error-category summaries
```

Principles
- **Original TSV is never edited.** The tracked `TaittiriyaSamhita-pada.tsv` is the pada text and the only truth: agreed fixes are made in it directly (`tsdata.edit_pada`), and git keeps the history. (Until 2026-12-06 fixes were an overlay, `corrections.tsv`; they are now written into the TSV.)
- Every sandhi/accent rule has an **id**; generator logs which rules fired, so we can count rule usage and find exceptions.
- Comparison is done at three strictness levels: (a) letters only, (b) letters + avagraha/anusvāra forms, (c) full with accents. Get (a) to ~100% first, then (b), then (c).

---

## 3. Phases

### Phase 0 — Data hygiene (small, mechanical)
1. Dedupe the 37 rows; flag any `SequenceNo` collisions with differing text.
2. Apply the encoding fixes above; list every PUA/odd char occurrence for manual decision.
3. Parse into JSON: `{id: "1.1.1.1", arsheya: "1.01.01.01", kanda: "प्रा", serial: 1, vakyas: [[pada,…],…]}`, each pada as `{form, iti_full?, parts?, pragrhya?, pluta?}`.
4. Extract the gold saṃhitā per panchāśat to the same id scheme.
5. **Sanity checks** before any sandhi: serial `[n]` vs `~(n)`; letter-count ratio pada vs saṃhitā per panchāśat (outliers = missing/extra text, wrong row mapping).

### Phase 1 — Letters-only sandhi (accents stripped)
Build rules in order of frequency; re-run after each batch and watch the match rate climb.

- **Pada token → base form**: drop `iti` portion; undo iti-sandhi for upasargas/pragṛhya (`प्रेति`→`प्र`, `एति`→`आ`, `अन्विति`→`अनु` …).
- **Vowel sandhi**: savarṇa-dīrgha, guṇa, vṛddhi, yaṇ, ayādi/avādi with elision (`ए॒+अ` → `अ॒ ` loss of y, TS keeps hiatus), pūrvarūpa with avagraha (`e/o + a → eऽ/oऽ`), TS-specific `आ + अ → आ ऽ` (`मा ऽघशꣳसः`), `आ + आ → आ ऽऽ`, pragṛhya exemptions.
- **Visarga sandhi**: `aḥ + voiced → o`, `aḥ + a → oऽ`, `aḥ + other vowel → a` (hiatus), `āḥ + voiced → ā`, `iḥ/uḥ + voiced → ir/ur`, `ḥ + c/t → ś/s`, `ḥ + k/p` (TS: stays ḥ / jihvāmūlīya?), `r + r` lengthening, `saḥ`/`eṣaḥ` rule.
- **Consonant sandhi**: voicing assimilation (`t + vowel/voiced → d`), nasal assimilation (`t + n → n`), `t + c/j/ś/l` (`c`, `j`, `cch`, `ll`), `m + consonant → ं`/homorganic nasal (TS uses `ङ्ग`, `ञ्च`, `न्त`, `म्प` written out), `m + r/ś/ṣ/s/h → ꣳ`, `n + c/t → ṃś/ṃs`, `n + j/ś`, `n + l → ँल्`, `n̐`/`ꣳ` before sibilants, `ṅ/ṇ/n` doubling after short vowel before vowel (`न्न`), `ch` doubling (`अच्छ`).
- **TS orthographic conventions** (likely sources of most "near misses"): `त्स → थ्स`, `सं + y/v/l → सय्यँ / सव्वँ / सल्लँ`, `र्ह` breaking, ṣatva/ṇatva across word boundary.
- **Pluta** carries `३` through.

Exit criterion: ≥ 98% of panchāśats match letter-for-letter; the rest are categorised.

### Phase 2 — Accents
1. Syllabify; decode each pada's accent into underlying U (udātta), A (anudātta), S (svarita: dependent vs independent/jātya).
2. Accent sandhi at merges: U+A→U, A+U→U (ekādeśa udātta), kṣaipra (`i/u` udātta → `y/v` before anudātta = independent svarita), praśliṣṭa, abhinihita (`eऽ`).
3. Re-render the **whole sentence** in Taittirīya notation: udātta unmarked, anudātta `॒` before udātta, svarita `॑`, pracaya (after svarita) unmarked, `᳚` dīrgha-svarita where svarita precedes udātta/svarita, sentence-initial anudātta run marked.
4. Validate (level c). Accent mismatches are often typos in *either* source — report both sides.

### Phase 3 — Triage & cleanup loop (the bulk of the human work)
For each non-matching panchāśat, `validate.py` emits a minimal diff at word granularity and a guessed category:
- `RULE` — generator gap (fix code; affects many rows)
- `PADA` — pada error (missing/extra/misspelt word, wrong accent) → proposed edit of the TSV
- `SAMHITA` — gold looks wrong (pada + rule agree with other occurrences) → separate list for you to decide; we don't silently change the gold
- `EXCEPTION` — genuine Vedic irregularity → recorded in an exceptions table with the reference

Report output: TSV + an HTML page (side-by-side diff, grouped by category, sortable) so you can review quickly.
Useful helper: a **lexicon** built from the pada (word → accented forms, frequencies). A pada word seen once with an accent pattern that conflicts with 20 other occurrences is a likely typo — catches errors even where sandhi hides them.

### Phase 4 — Book
- `kandas-pada/TaittiriyaSamhita-Pada-K-P.tex` generated per prashna: saṃhitā in main text, pada in a bottom apparatus stream on the same page (see Decisions §2).
- Order: kāṇḍa order (Ārṣeya order is Phase 5).
- Reuse `preamble.tex` / `mantra.sty`, add `SamhitaPadaBook-{kindle,kindle-scribe,print}.tex` matching the existing format scheme.
- Pada typesetting: `।` separators, `इति` forms, compound split `A-B` as in data.

---

## 4. Decisions (2026-12-03)
1. Gold saṃhitā errors: **report only, never fix** `kandas/` (unlikely to exist, esp. before kāṇḍa 6.1).
2. Layout: page split ~70/30 — saṃhitā in the main text block, the matching pada in a
   bottom "apparatus" region on the **same page** (like a critical edition). TeX approach:
   a second footnote stream (`manyfoot`/`bigfoot` `\newfootnote[para]{P}` with no marks, or
   `reledmac`'s critical-apparatus series) so pada flows with its saṃhitā and breaks across
   pages automatically. Prototype both on one prashna, pick the cleaner.
3. Compound splits shown **as in data** (`उप-आयवः`).
4. Order: first build in **kāṇḍa order**, aligned with the existing Samhita book.
   Ārṣeya order is a later phase (Phase 5).

## Phase 5 — Ārṣeya-order book (later)
- Data already carries `SequenceNo (Arsheya)` (`K.PP.AA.NN`) and the kāṇḍa label
  (प्रा / सौ / आ / वै) per panchāśat, so ordering is a sort, not new content.
- Needed: (a) ārṣeya kāṇḍa → prapāṭhaka → anuvāka headings and their names
  (column `विषयः` is currently empty — to be filled from a reference list);
  (b) a mapping table ārṣeya anuvāka ↔ TS anuvāka with daśinī/anuvāka-end lines,
  since `\anuvakamend` text belongs to TS anuvākas and may not apply when an ārṣeya
  anuvāka regroups panchāśats; (c) confirm no panchāśat belongs to two ārṣeya units (the 37 duplicate
  rows carry identical ārṣeya numbers, so they are plain duplicates).
- Output: `SamhitaPadaBook-Arsheya-*.tex`, reusing the same generated per-panchāśat
  saṃhitā+pada blocks — only the driver/ordering and headings differ.

## 5. Risks
- Some pada rows may be from a different recension/edition than the gold → would look like many `PADA` errors in one block; the per-row letter-ratio check in Phase 0 should surface this early.
- Accent rendering conventions (`᳚`, pracaya) are where the gold itself is likeliest to be inconsistent; keep accent validation separate so letter-level cleanup isn't blocked by it.

---

## Progress log

### 2026-12-03 — Phase 0 done, Phase 1 started
- Tools in `pada/`: `tsdata.py` (load/normalise/parse pada TSV + gold .tex), `padatoken.py`
  (iti/compound/upasarga/pragṛhya parsing), `translit.py` (Devanagari↔SLP1 + Vedic marks,
  exact round trip on all gold), `sandhi.py` (rules + choice points), `validate.py`,
  `phase0_check.py`. Build outputs in `kandas-pada/build/` (not source).
- Normalisation fixes applied: ऱ→र 519, comma conjunct-break 202, U+F204→ꣴ 56, nukta 21,
  U+F192 1, ZWNJ 1. Duplicates dropped (37). `corrections.tsv` started (7 rows).
- Findings so far (rules / conventions):
  - pada `।।` mid-row = verse-end pause (no sandhi across it); final `न्न्` after short vowel is
    kept only before a pause (`सम॒ञ्जन्न्।`), otherwise `न्`, doubled before vowels.
  - pada spells `सव्वँथ्सर`, `शय्योँः`, `रुन्द्धे`, `सत्त्र` where gold has `संवथ्सर`, `शंयोः`,
    `रुन्धे`, `सत्र` → orthographic map.
  - TS: `n+t` → `न्त` (no ꣳस्); `n+s` → `न्थ्स`; `t+s` → `थ्स`; `k+s` → `ख्स`; `ṭ+s` → `ट्थ्स`;
    `n+c` → `ꣴश्च`; ꣴ before conjunct, ꣳ before single consonant (to verify); ṣatva/ṇatva after
    upasargas; `तु+वै` → `त्वै`; `आ+अ` → `आऽ`, `आ+आ` → `आऽऽ`.
  - `एति॑` is ambiguous (आ+इति vs verb एति) — resolved per occurrence.
  - Lexical/conditional (being learned from data via choice points): e/o+a kept vs elided,
    visarga→s before p/k (`रायस्पोषम्`, `वाचस्पतिः`), saṃhitā-dīrgha (`अथा`, `भवा`, `अच्छा`),
    long vowel + n + vowel → ꣳ in verses (`महाꣳ इन्द्रः`) vs `पशूनेव` in prose.

### 2026-12-03 — Phase 1 status: 80.5% letter-exact (1,770 / 2,198 panchāśats)
Progression: 13% (naive) → 21% → 37% → 50% (choice points) → 60% → 72% → 80.5%.

Method: deterministic rules + **choice points** where TS practice is conditional/lexical.
`validate.py` (with `OPT=1`) picks, per junction, the alternative that matches gold and logs it
to `build/choices.json`. Those logs are then turned into deterministic rules / exception lists.
First tabulation (from panchāśats that fully match):

| junction | prose | verse |
|---|---|---|
| e/o + a: elide (ऽ) vs keep | 432 : 23 | 83 : 125 |
| aḥ + a: `ोऽ` vs `ो अ` | 952 : 38 | 206 : 230 |
| long V + n + V: `न` vs `ꣳ` | 457 : 17 | 42 : 80 |
| saṃhitā-dīrgha (final a/i/u lengthened) | 12 | 160 |
| ḥ + p/k → स्/ष् | 50 / 1633 | 69 / 590 |

Next:
1. Verse detection per half-verse (not per panchāśat); add accent features (is the `a` udātta?
   is it followed by a conjunct?) and re-tabulate; replace choice points with rules where ≥ ~98%
   consistent; the rest → `kandas-pada/exceptions.tsv` (word-pair keyed, reviewed).
2. Word-level spelling variants in gold (`इन्द्धे` vs `रुन्धे`, `र्द्ध्य`, `ऋख्साम`) → variant table.
3. Triage the remaining ~430 panchāśats with `show.py`: RULE / PADA / SAMHITA / EXCEPTION;
   PADA fixes → the TSV, SAMHITA → report only.
4. Then L1 (avagraha/anusvāra forms exact), L2 (spacing/daṇḍas), then Phase 2 accents.

### 2026-12-03 — Scope TS 1.1–5.7; new letter rules; Phase 2 (svaras) started
Scope for now: before TS 6.1 (1,614 panchāśats), `UPTO=6.1`.

Letters (L0): 90.5% with gold-checked choices, 60.4% on fixed rules alone (was 87.1 / 57.9).
New rules:
- vocative `-ओ` is pragṛhya only before `इति` in the pada; in saṃhitā `ओ`+vowel → `अव्`
  (`कृशानवेते`, `शतक्रतवुद्`) and `ओ`+`अ` → `ोऽ` (`अदब्धायोऽशीत`); the particles in -ओ (`अथो`, `उतो`,
  …) stay pragṛhya;
- `सुवः` and `अकः` are r-stems (`सुवरभि`, `अकरन्तर्वेदि`) except before r (`सुवो रोह`);
- `स इत्` → `सेत्` (choice); `ऊ षु`; `षु णः`/`उरु णः`; `k/ṭ + ś` → `क्छ/ट्छ`; `ks` → `ख्स` in words;
- pluta + visarga: dropped before a vowel, `र्` before a voiced consonant after ī/ū, kept otherwise;
- a lone `आ` (upasarga) merges without avagraha (`नाम्ना आ इहि` → `नाम्नेहि`).

Svaras (`accent.py`, `accent_check.py`, `accent_predict.py`): pada words are decoded to
underlying accents (U udātta / A anudātta / S independent svarita), joined with sandhi accent rules,
re-marked and compared with the gold mark by mark. **99.58% of marks agree; 1,220 / 1,614
panchāśats agree in every mark.**
Marking conventions found (identical in pada and gold):
- ॒ on the anudātta before an udātta/svarita; ॑ on the anudātta after an udātta (dependent
  svarita), but written ॒ when an udātta follows (`बा॒हुभ्या॒मिति॑`); after a svarita the anudāttas
  are pracaya (unmarked) up to the one before the next udātta.
- ᳚ is an ordinary svarita, written on a long vowel before a conjunct or at a pause
  (`हस्ता᳚भ्याम्`, `यो᳚ऽस्मान्`, `पु॒रस्ता᳚द्दे॒वेभ्यः`).
- the gold resets the marking at every daṇḍa.
- an udātta right after a svarita looks like pracaya; it is resolved by the following mark.
Sandhi accent rules: merged vowels are udātta if either was (P. 8.2.5); kṣaipra svarita
(i/u udātta → y/v before an anudātta vowel: `उ॒र्व॑न्तरि॑क्षम्`); abhinihita svarita (udātta e/o
absorbing an anudātta a: `भा॒गो॑ऽसि`); elided udātta a makes the preceding vowel udātta.
Pada-side readings: the head of `X इति` / `X-Y` loses its final accent to iti; it is taken from
the analysed last member, or (upasarga) from the rest of the word.

Review list: `kandas-pada/REVIEW.md`.
