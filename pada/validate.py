"""Generate samhita from pada and compare with gold.

Levels: L0 letters only (no accents/spaces/avagraha/dandas/'-'; nasal forms unified)
        L1 letters + avagraha + nasal forms (accents, spaces, dandas ignored)
        L2 L1 + spaces and dandas
Usage: [OPT=1] [UPTO=6.1] validate.py LEVEL [NSHOW] [words]
Writes kandas-pada/build/validate-L?.tsv.
"""
import difflib, os, re, sys
from collections import Counter, OrderedDict
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
from padatoken import parse_token
from translit import to_slp, to_dev
import sandhi as S

ACC = re.compile('[\\^_"]')
# particles ending in -o that stay pragrhya in samhita (P. 1.1.15 ot)
PRAGRHYA_O = {'aTo', 'uto', 'upo', 'mo', 'so', 'o', 'pro', 'ho', 'imo', 'taTo'}


def items_of(rec):
    out = [('boundary', rec['id'])]
    for vi, v in enumerate(rec['vakyas']):
        if vi:
            out.append(('vb',))
        for k, t in enumerate(v):
            if t == '||':
                out.append(('pause',))
                continue
            p = parse_token(t)
            kind = p['kind']
            nxt = v[k + 1] if k + 1 < len(v) else '||'
            alt = None
            if kind == 'upasarga' and p['head'] == 'आ':
                # एति॑ is ambiguous: आ + इति (upasarga) or the verb एति
                if nxt == '||' or k == len(v) - 1:
                    p, kind, alt = {'head': 'एति', 'kind': 'plain'}, 'plain', ('A', 'upasarga', 'eti-as-A')
                else:
                    alt = ('eti', 'plain', 'eti-as-verb')
            w = S.pada_head_slp(ACC.sub('', to_slp(p['head'])))
            prag = kind == 'pragrhya' or p.get('pragrhya', False)
            if prag and w.endswith('o') and w not in PRAGRHYA_O:
                prag = False      # vocative -o: pragrhya only before iti in the pada (P. 1.1.16)
            out.append(('w', w, prag, kind, alt, t))
    return out


def _lev(a, b):
    """Levenshtein distance, Myers/Hyyro bit-parallel (Python big ints)."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    m = len(a)
    peq = {}
    for i, c in enumerate(a):
        peq[c] = peq.get(c, 0) | (1 << i)
    mask = (1 << m) - 1
    hi = 1 << (m - 1)
    pv, mv, score = mask, 0, m
    for c in b:
        eq = peq.get(c, 0)
        xv = eq | mv
        xh = ((((eq & pv) + pv) & mask) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask)
        mh = pv & xh
        if ph & hi:
            score += 1
        elif mh & hi:
            score -= 1
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = mh | (~(xv | ph) & mask)
        mv = ph & xv
    return score


def dist(a, b):
    """Edit distance; trims common prefix/suffix first (alternatives differ locally)."""
    if a == b:
        return 0
    i, n = 0, min(len(a), len(b))
    while i < n and a[i] == b[i]:
        i += 1
    j = 0
    while j < n - i and a[-1 - j] == b[-1 - j]:
        j += 1
    a, b = a[i:len(a) - j], b[i:len(b) - j]
    if len(a) * len(b) <= 4000000:
        return _lev(a, b)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal')


class Aligned:
    """Baseline generated string aligned to gold; scores local edits cheaply."""
    def __init__(self, a, b):
        self.a, self.b = a, b
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        self.g = [0] * (len(a) + 1)
        self.wins = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            for k in range(i1, i2):
                self.g[k] = j1 + (k - i1) if op == 'equal' else j1
            if op != 'equal':
                self.wins.append((max(0, i1 - 12), i2 + 12))
        self.g[len(a)] = len(b)

    def near_diff(self, i, j):
        return any(not (j < w0 or i > w1) for w0, w1 in self.wins)

    def gain(self, c):
        """Return (old_local_dist - new_local_dist) for candidate string c."""
        a = self.a
        if c == a:
            return 0
        i, n = 0, min(len(a), len(c))
        while i < n and a[i] == c[i]:
            i += 1
        j = 0
        while j < n - i and a[-1 - j] == c[-1 - j]:
            j += 1
        if not self.near_diff(i, len(a) - j):
            return -1
        pad = 25
        a0, a1 = max(0, i - pad), min(len(a), len(a) - j + pad)
        c0, c1 = a0, len(c) - (len(a) - a1)
        g0, g1 = self.g[a0], self.g[a1]
        gw = self.b[g0:g1]
        return dist(a[a0:a1], gw) - dist(c[c0:c1], gw)


def optimise(items, goldn, level=1, return_choices=False):
    """Greedy choice-point selection against gold. Returns (gen, rules, chosen, log)."""
    log = []
    choices = {}
    gen, _ = S.generate(items, choices, log)
    pids = list(goldn)
    bidx = {it[1]: i for i, it in enumerate(items) if it[0] == 'boundary'}
    chosen = []
    al = {}

    def local(scope, ch):
        lo = max(0, bidx[scope[0]] - 4)
        k = pids.index(scope[-1]) + 1
        hi = bidx[pids[k]] + 4 if k < len(pids) else len(items)
        g, _ = S.generate(items[lo:hi], ch, None, lo)
        return g

    def aligned(scope):
        key = tuple(scope)
        if key not in al:
            al[key] = Aligned(''.join(norm(gen.get(q, ''), level) for q in scope),
                              ''.join(goldn[q] for q in scope))
        return al[key]

    for e in log:
        p = e['pid']
        if p not in goldn:
            continue
        nxt = pids[pids.index(p) + 1] if pids.index(p) + 1 < len(pids) else None
        scope = [p] + ([nxt] if nxt else [])
        A = aligned(scope)
        if A.a == A.b:
            continue
        best_k, best = 0, 0
        for k in range(1, e['n']):
            choices[e['c']] = k
            g2 = local(scope, choices)
            gain = A.gain(''.join(norm(g2.get(q, ''), level) for q in scope))
            if gain > best:
                best_k, best = k, gain
        if best_k:
            choices[e['c']] = best_k
            g2 = local(scope, choices)
            for q in scope:
                gen[q] = g2.get(q, '')
            al.clear()
            chosen.append(dict(e, c=list(e['c']), chosen=e['rules'][best_k]))
        else:
            choices.pop(e['c'], None)
    gen, rules = S.generate(items, choices)
    if return_choices:
        return gen, rules, chosen, log, choices
    return gen, rules, chosen, log


def generate_all(pada, gold=None, opt=False):
    anu = OrderedDict()
    for pid, rec in pada.items():
        anu.setdefault(pid.rsplit('.', 1)[0], []).append(rec)
    gen, rulec, chosen, alllog = {}, Counter(), [], []
    for recs in anu.values():
        items = [it for r in recs for it in items_of(r)]
        if opt:
            goldn = {r['id']: norm(gold_slp(gold[r['id']]['text']), 1) for r in recs}
            g, rules, ch, lg = optimise(items, goldn)
            chosen += ch
            alllog += [dict(x, c=list(x['c'])) for x in lg]
        else:
            g, rules = S.generate(items)
        gen.update(g)
        rulec.update(rules)
    if opt:
        import json
        T.dump_json({'chosen': chosen, 'log': alllog},
                    os.path.join(T.ROOT, 'kandas-pada', 'build', 'choices.json'))
    return gen, rulec


def gold_slp(text):
    s = ACC.sub('', to_slp(text))
    return s.replace('(१)', '')


def norm(s, level):
    s = s.replace('॥', '।').replace('~', ' ').replace('-', '')
    if level == 0:
        s = re.sub(r"['\s।]", '', s)
        s = re.sub(r'[M#$!]', 'M', s)
        s = re.sub(r'[NYRnm](?=[kKgGcCjJwWqQtTdDpPbBnmyvlSzsh])', 'M', s)
        s = s.replace('+', '').replace('dD', 'D')
    elif level == 1:
        s = re.sub(r'[\s।]', '', s)
    else:
        s = re.sub(r'\s*।\s*', ' । ', s)
        s = re.sub(r'\s+', ' ', s).strip()
    return s


def word_diffs(a, b):
    """a, b: normalised L2-ish strings; returns list of (gen_words, gold_words)."""
    wa, wb = a.split(), b.split()
    sm = difflib.SequenceMatcher(None, wa, wb, autojunk=False)
    return [(' '.join(wa[i1:i2]), ' '.join(wb[j1:j2]))
            for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']


def anuvaka_diffs(pids, gen, gold, level):
    """Align concatenated generated vs gold text of an anuvaka; attribute diffs to gold pids.
    Returns {pid: [(gen_snippet, gold_snippet), ...]} (SLP, level-normalised)."""
    gparts = [norm(gold_slp(gold[p]['text']), level) for p in pids]
    a = ''.join(norm(gen.get(p, ''), level) for p in pids)
    b = ''.join(gparts)
    starts, o = [], 0
    for g in gparts:
        starts.append(o)
        o += len(g)
    out = {p: [] for p in pids}
    if a == b:
        return out
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    import bisect
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        k = max(0, bisect.bisect_right(starts, j1) - 1)
        if j1 == j2 and k > 0 and j1 == starts[k]:
            k -= 1
        out[pids[k]].append((a[max(0, i1-8):i2+8], b[max(0, j1-8):j2+8], a[i1:i2], b[j1:j2],
                             a[max(0, i1-1):i1], a[i2:i2+1]))
    return out


def main(level=0, show=40, mode='chars'):
    pada, _, _ = T.load_pada()
    gold = T.load_gold()
    upto = os.environ.get('UPTO')  # e.g. UPTO=6.1 -> only panchashats before TS 6.1
    if upto:
        lim = tuple(map(int, upto.split('.')))
        pada = OrderedDict((k, v) for k, v in pada.items()
                           if tuple(map(int, k.split('.')))[:len(lim)] < lim)
    gen, rulec = generate_all(pada, gold, opt=bool(os.environ.get('OPT')))
    anu = OrderedDict()
    for pid in pada:
        anu.setdefault(pid.rsplit('.', 1)[0], []).append(pid)
    ok, rows, pats, examples = 0, [], Counter(), {}
    for pids in anu.values():
        lvl = 2 if mode == 'words' else level
        res = anuvaka_diffs(pids, gen, gold, lvl)
        for pid in pids:
            d = res[pid]
            if lvl == 2:
                d = [x for x in d if norm(x[2], level) != norm(x[3], level)]
            if not d:
                ok += 1
                continue
            for ga, gb, xa, xb, pre, post in d:
                key = pre + '[' + xa + '>' + xb + ']' + post
                pats[key] += 1
                examples.setdefault(key, (pid, ga, gb))
            rows.append((pid, len(d), ' | '.join(f'{to_dev(x[0])} → {to_dev(x[1])}' for x in d[:8])))
    print(f'L{level}: {ok}/{len(pada)} panchashats match ({100*ok/len(pada):.1f}%)')
    for k, c in pats.most_common(show):
        pid, ga, gb = examples[k]
        print(f'{c:5d}  {to_dev(k):24s} {pid:10s} {to_dev(ga)}  →  {to_dev(gb)}')
    out = os.path.join(T.ROOT, 'kandas-pada', 'build', f'validate-L{level}.tsv')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('id\tndiffs\tgenerated → gold\n')
        for r in rows:
            fh.write('\t'.join(map(str, r)) + '\n')
    return rulec


if __name__ == '__main__':
    lvl = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    mode = sys.argv[3] if len(sys.argv) > 3 else 'chars'
    rc = main(lvl, n, mode)
    if os.environ.get('RULES'):
        for k, c in rc.most_common():
            print(f'{c:7d} {k}')
