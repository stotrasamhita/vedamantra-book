"""Rudra pada-pāṭha (mantras/RudraPadaPatha.tex) = a second, hand-proofread pada for TS 4.5.

load_rudra() -> {pid: [tokens]} for the 27 panchāśats of TS 4.5 (the opening गणानां verse is skipped).
Run as a script: token-by-token comparison with the TSV pada of 4.5, differences classified.
"""
import difflib, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T

SRC = os.path.join(T.ROOT, 'mantras', 'RudraPadaPatha.tex')
SERIAL = re.compile(r'~?\(([०-९]+)\)')


def clean(s):
    s = s.replace('\\-', '').replace('\u200c', '').replace('\u200d', '')
    s = s.replace('\\akhkhi{}', 'ख्खि')
    s = s.replace('\uf1a2', '\u0952').replace('\uf175', '\u0951')   # Siddhanta PUA glyphs for ॒ / ॑
    s = re.sub(r'\\mbox\{([^}]*)\}', r'\1', s)
    s = s.replace('~', ' ')
    return s


def load_rudra():
    lines = open(SRC, encoding='utf-8').read().split('\n')
    body, started = [], False
    for ln in lines:
        if ln.startswith('नमः॑। ते॒। रु॒द्र॒'):
            started = True
        if not started or ln.startswith('\\') or ln.startswith('%'):
            continue
        body.append(clean(ln))
    text = ' '.join(body)
    parts = SERIAL.split(text)
    pada, _, _ = T.load_pada()
    pids = [k for k in pada if k.startswith('4.5.')]
    out = {}
    for i, pid in enumerate(pids):
        chunk = parts[2 * i]
        toks = []
        for t in re.split(r'(॥|।)', chunk):
            t = re.sub(r'\s+', ' ', t).strip()
            if t == '॥':
                toks.append('||')
            elif t and t != '।':
                toks.append(t)
        while toks and toks[-1] == '||':
            toks.pop()
        out[pid] = toks
    return out


def to_tsv_marks(t):
    """Rudra display conventions -> the TSV's: ᳚ -> ॑; a mark written after a final म् goes on its vowel."""
    t = t.replace('\u1cda', '\u0951')
    return re.sub('(म्)(\u0951)(?=$| )', r'\2\1', t)


def rudra_records(pada=None):
    """TSV-shaped records for TS 4.5 whose tokens come from the Rudra pada."""
    if pada is None:
        pada, _, _ = T.load_pada()
    out = {}
    for pid, toks in load_rudra().items():
        r = dict(pada[pid])
        r['vakyas'] = [[to_tsv_marks(t) for t in toks]]
        out[pid] = r
    return out


def tsv_tokens(rec):
    return [t for v in rec['vakyas'] for t in v if t != '||']


ACC = '\u0951\u0952\u1cda'


def kind(a, b):
    if a.replace('\u1cda', '\u0951') == b.replace('\u1cda', '\u0951'):
        return 'dirgha-svarita ᳚ vs ॑'
    na, nb = (re.sub('[' + ACC + ']', '', x) for x in (a, b))
    if na == nb:
        # svara positions differ
        def move_m(x):   # mark written after final म्/न्
            return re.sub('([' + ACC + ']+)([क-ह]्)$', r'\2\1', x)
        if move_m(a).replace('\u1cda', '\u0951') == move_m(b).replace('\u1cda', '\u0951') or \
                re.sub('([क-ह]्)([' + ACC + ']+)$', r'\1', a) == re.sub('([क-ह]्)([' + ACC + ']+)$', r'\1', b):
            return 'mark on final consonant'
        return 'svara'
    return 'letters'


def main():
    pada, _, _ = T.load_pada()
    rud = load_rudra()
    cnt, ex = Counter(), {}
    rows = []
    for pid, rt in rud.items():
        tt = tsv_tokens(pada[pid])
        rt = [t for t in rt if t != '||']
        sm = difflib.SequenceMatcher(None, tt, rt, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == 'equal':
                continue
            if op == 'replace' and i2 - i1 == j2 - j1:
                pairs = list(zip(tt[i1:i2], rt[j1:j2]))
            else:
                pairs = [(' । '.join(tt[i1:i2]), ' । '.join(rt[j1:j2]))]
            for a, b in pairs:
                k = kind(a, b) if op == 'replace' else op
                cnt[k] += 1
                ex.setdefault(k, []).append((pid, a, b))
                rows.append((pid, k, a, b))
    print('tokens: TSV', sum(len(tsv_tokens(pada[p])) for p in rud),
          'Rudra', sum(len([t for t in r if t != '||']) for r in rud.values()))
    for k, c in cnt.most_common():
        print(f'{c:5d} {k}')
        for pid, a, b in ex[k][:12]:
            print(f'        {pid:9s} TSV {a:28s} Rudra {b}')
    out = os.path.join(T.ROOT, 'kandas-pada', 'build', 'rudra-vs-tsv.tsv')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('id\tkind\tTSV\tRudra\n')
        for r in rows:
            fh.write('\t'.join(r) + '\n')
    print('->', out)


if __name__ == '__main__':
    main()
