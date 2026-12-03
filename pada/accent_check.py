"""Compare underlying accents of pada words with the gold samhita.

Usage: [UPTO=6.1] accent_check.py [NSHOW]
Both texts are decoded (accent.decode) into U/A/S per vowel; vowel sequences are aligned;
equal stretches compare accents vowel by vowel, unequal stretches (sandhi merges) are
tabulated as junction patterns.  Writes kandas-pada/build/accent-diffs.tsv.
"""
import difflib, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
from padatoken import parse_token
from translit import to_slp, to_dev
import accent as AC

UNDER = {'U': 'U', 'A': 'A', 's': 'A', 'S': 'S', 'P': 'P'}


def pada_vowels(rec):
    """[(vowel, accent, word_no, word_slp)] for the pada heads of a panchashat."""
    out = []
    wn = 0
    for v in rec['vakyas']:
        for t in v:
            if t == '||':
                continue
            p = parse_token(t)
            head = p['head']
            slp = to_slp(head)
            vm = AC.vowels_marks(slp)
            acc = [UNDER[a] for a in AC.decode([m for _, m, _, _ in vm])]
            fused = p['kind'] in ('upasarga', 'compound') and not re.search(' इति', t.split('-')[0])
            if p['kind'] == 'upasarga':
                # head is a plain table form: read the accents off the token itself
                tv = AC.vowels_marks(to_slp(t))
                acc = [UNDER[a] for a in AC.decode([m for _, m, _, _ in tv])][:len(vm)]
                fused = to_slp(head)[-1:] in AC.VOWELS
            if fused and acc:
                # the final vowel of the head merged with iti in the pada: take its accent
                # from the analysed last member, or (upasarga) from the rest of the word
                if p.get('parts'):
                    lv = AC.vowels_marks(to_slp(p['parts'][-1]))
                    la = AC.decode([m for _, m, _, _ in lv])
                    acc[-1] = UNDER[la[-1]] if la else acc[-1]
                else:
                    acc[-1] = 'A' if 'U' in acc[:-1] else 'U'
            for (vw, mk, _, _), a in zip(vm, acc):
                out.append((vw, UNDER[a], wn, slp, mk, t))
            wn += 1
    return out


def gold_vowels(text, reset_at_danda=True):
    slp = to_slp(text).replace('(१)', '')
    vm = AC.vowels_marks(slp)
    reset = set()
    if reset_at_danda:
        for m in re.finditer('।|॥', slp):
            k = sum(1 for v in vm if v[2] < m.start())
            reset.add(k)
    acc = AC.decode([m for _, m, _, _ in vm], reset, ambiguous=True)
    return [(v[0], UNDER[a], v[2], v[1]) for v, a in zip(vm, acc)], slp


def main(nshow=40):
    pada, _, _ = T.load_pada()
    gold = T.load_gold()
    upto = os.environ.get('UPTO')
    if upto:
        lim = tuple(map(int, upto.split('.')))
        pada = {k: v for k, v in pada.items() if tuple(map(int, k.split('.')))[:len(lim)] < lim}
    tot = agree = amb = 0
    perfect = 0
    pats = Counter()
    junc = Counter()
    ex = {}
    rows = []
    gdec = {}
    anus = {}
    for pid in pada:
        anus.setdefault(pid.rsplit('.', 1)[0], []).append(pid)
    for pids in anus.values():
        allv, off = [], 0
        texts = [gold[q]['text'] for q in pids]
        gv, gslp = gold_vowels(' '.join(texts))
        # split back by panchashat via vowel counts
        for q, t in zip(pids, texts):
            n = len(gold_vowels(t)[0])
            sl = gv[off:off + n]
            st = sl[0][2] if sl else 0
            gdec[q] = ([(v, a, pos - st, mk) for v, a, pos, mk in sl], gslp[st:])
            off += n
    for pid, rec in pada.items():
        pv = pada_vowels(rec)
        gv, gslp = gdec[pid]
        a = ''.join(x[0] for x in pv)
        b = ''.join(x[0] for x in gv)
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        bad = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == 'equal':
                for k in range(i2 - i1):
                    p, g = pv[i1 + k], gv[j1 + k]
                    if g[1] == 'P':
                        amb += 1
                        continue
                    tot += 1
                    if p[1] == g[1]:
                        agree += 1
                    else:
                        # first/last vowel of a pada word vs gold
                        w = p[2]
                        first = i1 + k == 0 or pv[i1 + k - 1][2] != w
                        last = i1 + k + 1 == len(pv) or pv[i1 + k + 1][2] != w
                        pos = 'first' if first else 'last' if last else 'mid'
                        key = f'{p[1]}>{g[1]} {pos} gmark={g[3] or "-"}'
                        pats[key] += 1
                        gs = gslp[max(0, g[2] - 12):g[2] + 8]
                        ex.setdefault(key, (pid, to_dev(p[3]), to_dev(gs)))
                        bad.append(f'{to_dev(p[3])}:{k}{p[1]}>{g[1]} [{to_dev(gs)}]')
            else:
                pj = ' '.join(f'{x[0]}{x[1]}' for x in pv[i1:i2])
                gj = ' '.join(f'{x[0]}{x[1]}' for x in gv[j1:j2])
                key = f'{pj} -> {gj}'
                junc[key] += 1
                ex.setdefault('J' + key, (pid, to_dev(pv[i1][3]) if i1 < len(pv) else '',
                                          to_dev(gslp[max(0, gv[j1][2] - 12):gv[j1][2] + 8]) if j1 < len(gv) else ''))
        if not bad:
            perfect += 1
        else:
            rows.append((pid, len(bad), ' | '.join(bad[:6])))
    print(f'ambiguous in gold notation (unmarked/॒ after svarita, skipped): {amb}')
    print(f'vowels compared: {tot}, accent agreement {agree} ({100*agree/tot:.2f}%)')
    print(f'panchashats with no accent disagreement (aligned vowels): {perfect}/{len(pada)}')
    print('--- disagreements (pada>gold) ---')
    for k, c in pats.most_common(nshow):
        print(f'{c:6d}  {k:28s} {ex[k]}')
    print('--- junction patterns (pada vowels -> gold vowels) ---')
    for k, c in junc.most_common(nshow):
        print(f'{c:6d}  {k:34s} {ex["J" + k]}')
    out = os.path.join(T.ROOT, 'kandas-pada', 'build', 'accent-diffs.tsv')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('id\tn\tdiffs\n')
        for r in rows:
            fh.write('\t'.join(map(str, r)) + '\n')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
