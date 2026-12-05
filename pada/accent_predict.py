"""Predict the samhita svara marks from the pada and compare them with the gold, mark by mark.

Pada words are decoded to underlying accents (accent_check.pada_vowels); the vowel stream is
aligned to the gold vowel stream of the anuvaka; sandhi accent rules are applied at junctions;
the result is re-marked (accent.encode) and compared with the gold marks (᳚ counted as ॑).

Usage: [UPTO=6.1] accent_predict.py [NSHOW]
Writes kandas-pada/build/accent-L3.tsv (panchashats with mark disagreements).
"""
import difflib, os, re, sys
from collections import Counter, OrderedDict
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import accent as AC
from accent_check import pada_vowels, UNDER
from translit import to_slp, to_dev

YAN_V = 'iIuUfF'


def merge(accs):
    if 'U' in accs:
        return 'U'
    if 'S' in accs:
        return 'S'
    return 'A'


LETTER = re.compile(r"[^\s'\-।॥^_\"+]")


def letters(slp):
    """Accentless letters of an SLP string with their positions."""
    return [(m.group(), m.start()) for m in LETTER.finditer(slp)]


def predict(pv, gv, pslp, gslp):
    """pv: pada vowels [(v, acc, wn, slp, mk, pos)], gv: gold vowels [(v, acc, pos, mk)];
    pslp/gslp: the texts they index.  Letters are aligned; vowels of each aligned block are
    mapped, and sandhi accent rules applied.  Returns (pred, why, src) aligned to gv."""
    pl, gl = letters(pslp), letters(gslp)
    pvi = {pos: k for k, x in enumerate(pv) for pos in [x[5]]}
    gvi = {x[2]: k for k, x in enumerate(gv)}
    a = ''.join(c for c, _ in pl)
    b = ''.join(c for c, _ in gl)
    pred = [None] * len(gv)
    why = [''] * len(gv)
    src = [None] * len(gv)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    carry = None
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        PI = [pvi[pl[i][1]] for i in range(i1, i2) if pl[i][1] in pvi]
        GI = [gvi[gl[j][1]] for j in range(j1, j2) if gl[j][1] in gvi]
        P = [pv[i][1] for i in PI]
        if carry and GI:
            cv, ca = carry
            if op == 'equal' or len(PI) == len(GI):
                j0 = GI[0]
        if op == 'equal' or (len(PI) == len(GI) and PI):
            for i, j in zip(PI, GI):
                pred[j], src[j] = pv[i][1], i
                if op != 'equal':
                    why[j] = 'replace'
        elif not GI and PI:
            # vowel(s) lost: yan (i/u/r -> y/v/r) or elision (avagraha)
            dv, da = pv[PI[-1]][0], P[-1]
            i = PI[-1]
            word_initial = i > 0 and pv[i - 1][2] != pv[i][2]
            nxt = pv[i + 1] if i + 1 < len(pv) and pv[i + 1][2] != pv[i][2] else None
            # a word-final अ/आ before a word beginning with आ is absorbed into that आ (ऽऽ):
            # ति॒ न आर्ति॑म् -> ति॒ नाऽऽर्ति॒म्; before a short अ it is the अ that is elided (ऽ)
            fwd = dv in 'aA' and nxt is not None and nxt[0] == 'A'
            if dv in YAN_V or not word_initial or fwd:
                carry = (dv, da)         # merges into the following vowel
                continue
            jp = max((j for j in range(len(gv)) if gv[j][2] < gl[j1][1] if j1 < len(gl)), default=None) \
                if j1 < len(gl) else len(gv) - 1
            if jp is not None and pred[jp] is not None:
                L = pred[jp]
                if L == 'U' and da == 'A' and gv[jp][0] in 'eo':
                    pred[jp], why[jp] = 'S', 'abhinihita'
                elif L != 'U' and da == 'U':
                    pred[jp], why[jp] = 'U', 'elided-U'
            continue
        elif len(GI) == 1 and PI:
            j = GI[0]
            src[j] = PI[0]
            if len(P) == 2 and P[0] == 'U' and P[1] == 'A' and gv[j][0] in 'eo' and pv[PI[1]][0] == 'a':
                pred[j], why[j] = 'S', 'abhinihita'
            else:
                pred[j], why[j] = merge(P), 'merge'
        elif GI and PI:
            for k, j in enumerate(GI):
                i = PI[min(k, len(PI) - 1)]
                pred[j], src[j], why[j] = pv[i][1], i, 'replace'
        if carry and GI:
            cv, ca = carry
            j = GI[0]
            if ca == 'U' and pred[j] == 'A':
                pred[j], why[j] = ('S', 'kshaipra') if cv in YAN_V else ('U', 'merge-next')
            elif ca == 'U' and pred[j] is None:
                pred[j] = 'U'
        if GI:
            carry = None
    return pred, why, src


def gold_stream(texts):
    slp = to_slp(' '.join(texts)).replace('(१)', '')
    vm = AC.vowels_marks(slp)
    dec = AC.decode([m for _, m, _, _ in vm])
    return [(v[0], UNDER[d], v[2], v[1]) for v, d in zip(vm, dec)], slp


def norm_mark(m):
    m = m.replace('"', '^')
    return '^' if '^' in m else '_' if '_' in m else ''


def analyse_anuvaka(pids, pada, gold, reset_danda=True):
    """Predicted marks for an anuvaka. Returns dict(pv, gv, gslp, bounds, pred, why, src, marks)."""
    pv, parts, off = [], [], 0
    wn0 = 0
    for q in pids:
        words = OrderedDict()
        for x in pada_vowels(pada[q]):
            words.setdefault(x[2], (x[3], []))[1].append(x)
        for wn, (wslp, vs) in words.items():
            vm = AC.vowels_marks(wslp)
            for x, v in zip(vs, vm):
                pv.append((x[0], x[1], wn0 + wn, x[3], x[4], off + v[2], x[5], q))
            parts.append(wslp)
            off += len(wslp) + 1
        wn0 += len(words)
    pslp = ' '.join(parts)
    texts = [gold[q]['text'] for q in pids]
    gv, gslp = gold_stream(texts)
    bounds, off = [], 0
    for q, t in zip(pids, texts):
        off += len(to_slp(t).replace('(१)', '')) + 1
        bounds.append(off)
    pred, why, src = predict(pv, gv, pslp, gslp)
    filled = [p if p is not None else g[1] for p, g in zip(pred, gv)]
    reset = set()
    if reset_danda:
        for m in re.finditer('।|॥', gslp):
            reset.add(sum(1 for v in gv if v[2] < m.start()))
    marks = AC.encode([{'s': 'A'}.get(x, x) for x in filled], reset)
    return dict(pv=pv, gv=gv, gslp=gslp, bounds=bounds, pred=pred, why=why, src=src, marks=marks)


def main(nshow=40, reset_danda=True):
    pada, _, _ = T.load_pada()
    gold = T.load_gold()
    upto = os.environ.get('UPTO')
    anus = OrderedDict()
    for pid in pada:
        if upto and tuple(map(int, pid.split('.'))) >= tuple(map(int, upto.split('.'))):
            continue
        anus.setdefault(pid.rsplit('.', 1)[0], []).append(pid)
    tot = ok = 0
    pats, ex = Counter(), {}
    bad_pid = Counter()
    rows = []
    npid = 0
    for pids in anus.values():
        npid += len(pids)
        R = analyse_anuvaka(pids, pada, gold, reset_danda)
        pv, gv, gslp, bounds = R['pv'], R['gv'], R['gslp'], R['bounds']
        pred, why, src, marks = R['pred'], R['why'], R['src'], R['marks']

        def pv_word(k):
            i = src[k]
            if i is None:
                return ''
            w = pv[i]
            vi = sum(1 for x in pv[:i] if x[2] == w[2])
            return f'{to_dev(w[3])}#{vi + 1}:{w[1]}'
        for k, (g, m) in enumerate(zip(gv, marks)):
            if pred[k] is None:
                continue
            tot += 1
            gm = norm_mark(g[3])
            if gm == m:
                ok += 1
                continue
            q = pids[next(i for i, bd in enumerate(bounds) if g[2] < bd)]
            bad_pid[q] += 1
            st = max(0, g[2] - 16)
            ctx = to_dev(gslp[st:g[2]]) + '⟨' + to_dev(gslp[g[2]:g[2] + 1]) + '⟩' + to_dev(gslp[g[2] + 1:g[2] + 10])
            ctx = re.sub('^[\u093e-\u094d\u0951\u0952\u1cda]+', '', ctx)
            key = f'gen {m or "-"} gold {gm or "-"} {why[k] or "plain"}'
            pats[key] += 1
            ex.setdefault(key, (q, ctx))
            rows.append((q, ctx, m or '-', gm or '-', why[k], pv_word(k)))
    print(f'marks compared: {tot}; agree {ok} ({100*ok/tot:.2f}%)')
    print(f'panchashats with all marks agreeing: {npid - len(bad_pid)}/{npid}')
    for k, c in pats.most_common(nshow):
        print(f'{c:6d}  {k:34s} {ex[k]}')
    out = os.path.join(T.ROOT, 'kandas-pada', 'build', 'accent-L3.tsv')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('id\tgold context\tgenerated\tgold\trule\tpada word#vowel:accent\n')
        for r in rows:
            fh.write('\t'.join(r) + '\n')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40, os.environ.get('RESET', '1') == '1')
