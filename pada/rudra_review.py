"""Export the Rudram (TS 4.5) review: TSV pada vs Rudra pada-pāṭha, and saṃhitā suspects.

Usage: rudra_review.py   -> kandas-pada/rudra-review/items.json
Pada items: every word where the TSV pada (before the Rudra-based corrections) and the Rudra pada differ
in content (display conventions removed with padastyle; the TSV's न्न् spelling ignored).  Each carries
the saṃhitā words it produces and the evidence: the anuvāka is rebuilt with each reading and scored
against the saṃhitā (letters and svara marks).
Saṃhitā items: places where the rebuilt saṃhitā still disagrees with the book, with a suggestion.
"""
import copy, difflib, hashlib, json, os, re, sys
from collections import OrderedDict
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import validate as V
import sandhi as S
import accent_predict as AP
import padastyle as PS
from rudra import load_rudra, to_tsv_marks
from translit import to_dev
from review_export import gold_words, plain

OUT = os.path.join(T.ROOT, 'kandas-pada', 'rudra-review', 'items.json')


def hid(*parts):
    return hashlib.sha1('|'.join(parts).encode()).hexdigest()[:10]


def load_pre_rudra():
    """The TSV pada with every correction except the Rudra-based ones."""
    orig = T.load_corrections

    def no_rudra():
        c = orig()
        return {k: [x for x in v if not x[2].startswith('Rudra')] for k, v in c.items()}
    T.load_corrections = no_rudra
    try:
        return T.load_pada()[0]
    finally:
        T.load_corrections = orig


def build(src, pids, gold):
    """Rebuild an anuvāka. Returns (n letter diffs, n svara diffs, word map) where word map
    gives, per (pid, token#), the gold word indices it produced."""
    items, owner = [], []
    for q in pids:
        k = 0
        for it in V.items_of(src[q]):
            items.append(it)
            if it[0] == 'w':
                owner.append((q, k)); k += 1
            else:
                owner.append(None)
    goldn = {q: V.norm(V.gold_slp(gold[q]['text']), 1) for q in pids}
    gen, _, _, _, ch = V.optimise(items, goldn, return_choices=True)
    bad = V.anuvaka_diffs(pids, gen, gold, 0)
    L = sum(len(bad[q]) for q in pids)
    A = AP.analyse_anuvaka(pids, src, gold)
    Sv = sum(1 for k, (g, m) in enumerate(zip(A['gv'], A['marks']))
             if A['pred'][k] is not None and AP.norm_mark(g[3]) != m)
    wmap = {}
    for q in pids:
        wmap.update(word_map(src[q], gold[q]['text'], q))
    return L, Sv, wmap


def word_map(rec, gtext, q):
    """{(q, token#): (j1, j2)} gold word span of each pada token, by letter alignment."""
    a, apos = [], []
    k = 0
    for it in V.items_of(rec):
        if it[0] != 'w':
            continue
        for c in re.sub('[^A-Za-z]', '', it[1]):
            a.append(c); apos.append(k)
        k += 1
    gws = [plain(w) for w in gold_words(gtext)]
    b, bpos = [], []
    for j, w in enumerate(gws):
        for c in re.sub('[^A-Za-z]', '', w):
            b.append(c); bpos.append(j)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        for d in range(blk.size):
            t, j = apos[blk.a + d], bpos[blk.b + d]
            lo, hi = hit.get(t, (j, j))
            hit[t] = (min(lo, j), max(hi, j))
    return {(q, t): (lo, hi + 1) for t, (lo, hi) in hit.items()}


def ctx(gold, q, span, n=4):
    ws = gold_words(gold[q]['text'])
    j1, j2 = span
    return (to_dev(' '.join(ws[max(0, j1 - n):j1])), to_dev(' '.join(ws[j1:j2])),
            to_dev(' '.join(ws[j2:j2 + n])))


def main():
    gold = T.load_gold()
    cur = T.load_pada()[0]
    pre = load_pre_rudra()
    rud = load_rudra()
    refs = T.prashna_refs(cur)
    anus = OrderedDict()
    for q in rud:
        anus.setdefault(q.rsplit('.', 1)[0], []).append(q)
    items = []
    for anu, pids in anus.items():
        base = build(pre, pids, gold)
        print(anu, 'letters', base[0], 'svara', base[1], flush=True)
        for q in pids:
            ptoks = [t for v in pre[q]['vakyas'] for t in v if t != '||']
            ctoks = [t for v in cur[q]['vakyas'] for t in v if t != '||']
            rtoks = [t for t in rud[q] if t != '||']
            flat = [(vi, k) for vi, v in enumerate(pre[q]['vakyas']) for k, t in enumerate(v) if t != '||']
            for i, (a, b) in enumerate(zip(ptoks, rtoks)):
                sa = PS.style(a.replace('न्न्', 'न्')).replace('‌', '')
                sb = b.replace('‌', '')
                if sa == sb:
                    continue
                Q = dict(pre); r = copy.deepcopy(pre[q])
                vi, k = flat[i]; r['vakyas'][vi][k] = to_tsv_marks(b); Q[q] = r
                alt = build(Q, pids, gold)
                dl, ds = alt[0] - base[0], alt[1] - base[1]
                if dl < 0 or (dl == 0 and ds < 0):
                    ev = 'rudra'
                elif dl > 0 or ds > 0:
                    ev = 'tsv'
                else:
                    ev = 'none'
                b4, w, af = ctx(gold, q, base[2].get((q, i), (0, 0)))
                items.append(dict(
                    id='pada-' + q + '-' + hid(a, b), kind='pada', pid=q, ref=refs[q], anu=anu,
                    tsv=PS.style(a), rudra=b, current=PS.style(ctoks[i]),
                    applied='rudra' if ctoks[i] != a else '',
                    evidence=ev, letters=[base[0], alt[0]], svara=[base[1], alt[1]],
                    before=b4, word=w, after=af,
                    tsv_raw=a, rudra_raw=to_tsv_marks(b), cur_raw=ctoks[i],
                    prev=' । '.join(PS.style(t) for t in ptoks[max(0, i - 2):i]),
                    next=' । '.join(PS.style(t) for t in ptoks[i + 1:i + 3])))
    # saṃhitā suspects: where the saṃhitā rebuilt from the current pada still disagrees
    from review_export import letter_items, svara_items
    GIRI = ('Follows from choosing TSV’s गि॒रि॒श॒न्त on the pada card. The Rudra pada (गिरि॑शन्त), this '
            'saṃhitā and Rudraprashna (शन्त॑मया॒ गिरि॑शन्ता॒भि) all accent the vocative here. Choosing Rudra on '
            'that card makes this one go away.')
    NOTES = {
        'ग्रा॒मे॑': 'ग्रा is udātta (pada ग्रामे॑), so it takes no mark; the ॒ looks stray',
        'तया॒स्मान् वि॒श्वत॒स्त्वम॑यक्ष॒मया॒': 'pada अ॒य॒क्ष्मया॑ (no अ between क्ष and म); with the marks this gives त्वम॑य॒क्ष्मया॒',
        'शन्त॑मया॒': GIRI,
        'गिरि॑शन्ता॒भि': GIRI,
        'ब्भुज': 'pada भु॒ज॒. Is the doubled ब्भ (after परि॑ and a space) the recitation tradition, or a typo?',
        'रु॒द्रोत': 'vocative रुद्र mid-pāda is unaccented; उ॒त has udātta on त, so ॒ belongs on द्रो',
        'इष॑वः': 'last word of 4.5.3: the ॒ before परा (udātta) is not written at this panchāśat end',
        'पिना॑कं': 'last word of 4.5.24: the ॒ before बिभ्र॒त् (udātta) is not written at this panchāśat end',
    }
    for it in letter_items(cur, gold, anus) + svara_items(cur, gold, anus):
        g = it['gold_old']
        SUG = {'तया॒स्मान् वि॒श्वत॒स्त्वम॑यक्ष॒मया॒': 'तया॒स्मान् वि॒श्वत॒स्त्वम॑य॒क्ष्मया॒'}
        sug = it['gen'] if it['kind'] == 'svara' else SUG.get(g, g)
        note = NOTES.get(g, '')
        items.append(dict(
            id='samhita-' + it['pid'] + '-' + hid(g, it['gen']), kind='samhita', pid=it['pid'],
            ref=refs[it['pid']], anu=it['pid'].rsplit('.', 1)[0], before=it['before'], word=g,
            after=it['after'], gen=it['gen'], gold_new=sug, pada=it['pada'], note=note,
            what=it['kind']))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        fh.write('{"items": [\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in items) + '\n]}\n')
    from collections import Counter
    print(Counter(x['kind'] for x in items), '->', OUT)


if __name__ == '__main__':
    main()
