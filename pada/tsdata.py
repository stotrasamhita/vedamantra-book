"""Loading and normalising the Taittiriya Samhita pada TSV and the gold samhita.

Panchashat ids are TS numbers "K.P.A.N" (no zero padding) everywhere.
"""
import glob
import json
import os
import re
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# TS-ordered, one line per panchashat: TS | pada | SequenceNo | SequenceNo (Arsheya) | kanda | vishaya | date
# (derived from the original pada-pAtha.tsv, which is kept locally but not tracked)
PADA_TSV = os.path.join(ROOT, 'kandas-pada', 'TaittiriyaSamhita-pada.tsv')
CORRECTIONS_TSV = os.path.join(ROOT, 'kandas-pada', 'corrections.tsv')
KANDAS = os.path.join(ROOT, 'kandas')

UDATTA = '\u0951'      # ॑  (svarita mark in Taittiriya notation)
ANUDATTA = '\u0952'    # ॒
DSVARITA = '\u1cda'    # ᳚
ACCENTS = UDATTA + ANUDATTA + DSVARITA

DEV_DIGITS = str.maketrans('0123456789', '०१२३४५६७८९')

# --- normalisation -----------------------------------------------------------

# (pattern, replacement, rule-id); applied in order to pada text.
PADA_FIXES = [
    ('\u0931', '\u0930', 'rra->ra'),            # ऱ used for repha
    (',', '', 'comma-conjunct-break'),          # र्,ह  ल्,श  -> plain conjunct
    ('\uf204', '\ua8f4', 'pua-f204->ꣴ'),        # legacy glyph for ꣴ
    ('\uf192', '', 'pua-f192-junk'),
    ('\u0943\u093c', '\u0944', 'ृ+nukta->ॄ'),     # पि॒तृ़न् = पितॄन्
    ('\u093c', '', 'nukta'),
    ('\u200c', '', 'zwnj'),
]


def normalize_pada(text, log=None):
    for old, new, rid in PADA_FIXES:
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            if log is not None:
                log[rid] = log.get(rid, 0) + n
    # pluta written with ascii digit: (4) -> (४)
    text = re.sub(r'\((\d)\)', lambda m: '(' + m.group(1).translate(DEV_DIGITS) + ')', text)
    return text


def prashna_refs(ids):
    """{K.P.A.N: 'K.P.n'} where n counts the panchāśats through the praśna (the book's numbering)."""
    out, cnt = {}, {}
    for pid in sorted(ids, key=id_key):
        pr = '.'.join(pid.split('.')[:2])
        cnt[pr] = cnt.get(pr, 0) + 1
        out[pid] = f'{pr}.{cnt[pr]}'
    return out


def tsid(seq):
    """'6.01.01.02.01' -> '1.1.2.1'"""
    parts = seq.split('.')
    return '.'.join(str(int(p)) for p in parts[1:])


def id_key(i):
    return tuple(int(x) for x in i.split('.'))


# --- pada --------------------------------------------------------------------

VAKYA_RE = re.compile(r'^\d+[A-Z]*$')
SERIAL_RE = re.compile(r'\s*(?:।।|॥|।)?\s*\[(\d+)\]\s*$')


def parse_pada_row(text):
    """Return (vakyas, serial). vakyas = list of lists of raw pada tokens."""
    m = SERIAL_RE.search(text)
    serial = int(m.group(1)) if m else None
    if m:
        text = text[:m.start()]
    vakyas = []
    text = text.replace('।।', '। || ।').replace('॥', '। || ।')
    for tok in text.split('।'):
        tok = tok.strip()
        if not tok:
            continue
        if VAKYA_RE.match(tok):
            vakyas.append([])
            continue
        if not vakyas:
            vakyas.append([])
        vakyas[-1].append(tok)
    if m and re.search('।।|॥', m.group(0)) and vakyas and vakyas[-1] and vakyas[-1][-1] != '||':
        vakyas[-1].append('||')            # a ṛk ending with the panchāśat: keep its pause
    return vakyas, serial


def load_corrections():
    """corrections.tsv: id <TAB> old <TAB> new <TAB> reason. Applied to normalised text."""
    out = {}
    if not os.path.exists(CORRECTIONS_TSV):
        return out
    for line in open(CORRECTIONS_TSV, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        cols = line.rstrip('\n').split('\t')
        out.setdefault(cols[0], []).append((cols[1], cols[2], cols[3] if len(cols) > 3 else ''))
    return out


def load_pada(apply_corrections=True):
    """OrderedDict id -> record, in TS order. Duplicate rows are dropped (checked identical)."""
    rows = open(PADA_TSV, encoding='utf-8').read().split('\n')[1:]
    corr = load_corrections() if apply_corrections else {}
    recs, issues, fixlog = {}, [], {}
    for lineno, line in enumerate(rows, start=2):
        if not line.strip():
            continue
        c = line.split('\t')
        pid, c = c[0], c[1:]
        raw = c[0]
        if pid in recs:
            if recs[pid]['raw'] != raw:
                issues.append(('DUP-DIFFERENT', pid, lineno))
            continue
        text = normalize_pada(raw, fixlog)
        for old, new, _ in corr.get(pid, []):
            if text.count(old) != 1:
                issues.append(('CORRECTION-NOT-UNIQUE', pid, old))
            text = text.replace(old, new, 1)
        vakyas, serial = parse_pada_row(text)
        recs[pid] = OrderedDict(
            id=pid, line=lineno, arsheya=c[2], arsheya_kanda=c[3],
            serial=serial, raw=raw, text=text, vakyas=vakyas)
    ordered = OrderedDict((k, recs[k]) for k in sorted(recs, key=id_key))
    return ordered, issues, fixlog


# --- gold samhita ------------------------------------------------------------

GOLD_STRIP = [
    (r'\\-', ''),
    (r'\\mbox\{\}', ''),
    (r'\\\\', ' '),
    (r'\\ip\b', ''),
    (r'\\nopagebreak(\[\d\])?', ''),
    (r'\\uwave\{([^}]*)\}', r'\1'),
    (r'\\mbox\{(.*?)\}', r'\1'),
]
SERIAL_GOLD_RE = re.compile(r'~?\(([०-९]+)\)')
DEV2INT = {c: i for i, c in enumerate('०१२३४५६७८९')}


def dev_int(s):
    return int(''.join(str(DEV2INT[c]) for c in s))


def clean_gold_line(s):
    for pat, rep in GOLD_STRIP:
        s = re.sub(pat, rep, s)
    return s


def load_gold():
    """OrderedDict id -> {id, file, text, serial}. text keeps accents, dandas, avagraha."""
    files = sorted(glob.glob(os.path.join(KANDAS, 'TaittiriyaSamhita-[1-7]-[0-9]*.tex')),
                   key=lambda f: id_key(re.search(r'(\d+-\d+)\.tex', f).group(1).replace('-', '.')))
    out = OrderedDict()
    for f in files:
        cur = None
        for line in open(f, encoding='utf-8'):
            line = line.rstrip('\n')
            m = re.match(r'^%(\d+\.\d+\.\d+\.\d+)\s*$', line)
            if m:
                pid = m.group(1)
                cur = None if pid.endswith('.0') else pid
                if cur:
                    out[cur] = {'id': cur, 'file': os.path.basename(f), 'lines': [], 'serial': None}
                continue
            if cur is None:
                continue
            if not line.strip() or line.startswith('{') or re.match(r'\\[a-zA-Z]', line):
                if out[cur]['lines'] and not line.strip():
                    cur = None
                continue
            out[cur]['lines'].append(line)
    for rec in out.values():
        s = clean_gold_line(' '.join(rec.pop('lines')))
        ms = list(SERIAL_GOLD_RE.finditer(s))
        m = ms[-1] if ms else None
        if m and not s[m.end():].strip():
            rec['serial'] = dev_int(m.group(1))
            s = s[:m.start()]
        rec['text'] = re.sub(r'\s+', ' ', s).strip()
    return out


def dump_json(obj, path):
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
