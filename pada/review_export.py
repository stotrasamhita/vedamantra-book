"""Export pada-vs-gold disagreements as review items for the review page.

Usage: [UPTO=6.1] review_export.py [OUT]   (default kandas-pada/review/items.json)
Two kinds of item:
  letters  word-level differences between the samhita generated from the pada (with the
           gold-checked sandhi choices) and the gold, with the pada tokens that produced them;
  svara    words whose svara marks differ from those predicted from the pada.
Item ids are content-based, so decisions survive a re-export until the text changes.
"""
import difflib, hashlib, json, os, re, sys, time
from collections import OrderedDict
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import validate as V
import sandhi as S
import accent_predict as AP
from translit import to_slp, to_dev

ACCS = '^_"'
WORDSEP = re.compile(r'[\s।॥]')


def iid(kind, pid, *parts):
    h = hashlib.sha1('|'.join((kind, pid) + parts).encode()).hexdigest()[:10]
    return f'{kind}-{pid}-{h}'


def gold_words(text):
    """Accented SLP words of a gold panchashat, split as V.norm(level 2) splits."""
    s = to_slp(text).replace('(१)', '').replace('॥', '।').replace('~', ' ').replace('-', '')
    s = re.sub(r'\s*।\s*', ' । ', s)
    return re.sub(r'\s+', ' ', s).strip().split(' ')


def plain(w):
    return re.sub('[' + re.escape(ACCS) + ']', '', w)


def _last_word(text):
    """A panchashat's last word, plain SLP; None when it is hyphenated to the next."""
    t = re.sub(r'~?\(\S*\)|\\[a-zA-Z]+|[{}~]', ' ', text).strip()
    if t.endswith('-'):
        return None
    w = plain_slp(t.split()[-1]) if t.split() else None
    return w


def _first_word(text):
    t = re.sub(r'~?\(\S*\)|\\[a-zA-Z]+|[{}~]', ' ', text).split()
    return plain_slp(t[0]) if t else None


def plain_slp(w):
    return re.sub(r"[\^_\"'#]", '', to_slp(w)).replace('-', '')


def letter_items(pada, gold, anus):
    out = []
    for anu, pids in anus.items():
        recs = [pada[q] for q in pids]
        items = [it for r in recs for it in V.items_of(r)]
        goldn = {q: V.norm(V.gold_slp(gold[q]['text']), 1) for q in pids}
        S.PAUSE_PIDS = S.pause_pids(pids, {q: V.items_of(pada[q]) for q in pids},
                                    {q: _last_word(gold[q]['text']) for q in pids},
                                    {q: _first_word(gold[q]['text']) for q in pids})
        gen, _, _, _, choices = V.optimise(items, goldn, return_choices=True)
        srcmap = {}
        gen, _ = S.generate(items, choices, srcmap=srcmap)
        bad = V.anuvaka_diffs(pids, gen, gold, 0)
        # per panchāśat word lists; a word split across a panchāśat end (उद॑जय॒- | द्वरु॑णो॒ in the
        # saṃhitā, उदजयद्- | वरुणो rebuilt) is joined and compared in the second panchāśat
        W = {}
        for q in pids:
            chunks = list(srcmap.get(q, []))
            W[q] = [[V.norm(c[0], 2) for c in chunks], [c[1] for c in chunks], gold_words(gold[q]['text'])]
        for a_, b_ in zip(pids, pids[1:]):
            gsplit = gold[a_]['text'].rstrip().rstrip('~').endswith('-')
            nsplit = bool(srcmap.get(a_)) and srcmap[a_][-1][0].rstrip().endswith('-')
            if not (gsplit or nsplit):
                continue
            A_, B_ = W[a_], W[b_]
            # the splitting side always joins its two halves; the other side may have put the
            # whole word on either side of the boundary (वो | भक्षीयेत्याहो against भक्षी॒ये- | त्या॒हो,
            # or पुरोडाशो | भवति against पुरो॒डाशो॑- | भवति): it joins only if that fits better
            if A_[0] and B_[0] and A_[2] and B_[2]:
                def close(x, y):
                    return difflib.SequenceMatcher(None, V.norm(x, 0), V.norm(y, 0)).ratio()
                gj = plain(A_[2][-1] + B_[2][0])
                nj = A_[0][-1] + B_[0][0]
                if gsplit and not nsplit:
                    join_n, join_g = close(nj, gj) > close(B_[0][0], gj), True
                elif nsplit and not gsplit:
                    join_g, join_n = close(gj, nj) > close(plain(B_[2][0]), nj), True
                else:
                    join_g = join_n = True
                if join_n:
                    B_[0][0] = A_[0].pop() + B_[0][0]
                    B_[1][0] = A_[1].pop() + B_[1][0]
                if join_g:
                    B_[2][0] = A_[2].pop() + B_[2][0]
            bad[b_] = bad[b_] or bad[a_]
        for q in pids:
            if not bad[q]:
                continue
            gw, gsrc, gold_acc = W[q]
            gold_pl = [plain(w) for w in gold_acc]
            sm = difflib.SequenceMatcher(None, gw, gold_pl, autojunk=False)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == 'equal':
                    continue
                a, b = ' '.join(gw[i1:i2]), ' '.join(gold_pl[j1:j2])
                if V.norm(a, 0) == V.norm(b, 0):
                    continue
                toks, seen = [], set()
                for k in range(max(0, i1 - (1 if i1 == i2 else 0)), max(i2, i1 + 1)):
                    for ii in (gsrc[k] if k < len(gsrc) else []):
                        it = items[ii]
                        if it[0] == 'w' and ii not in seen:
                            seen.add(ii)
                            toks.append(it[5])
                g_old = ' '.join(gold_acc[j1:j2])
                p_old = ' । '.join(toks)
                out.append(dict(
                    id=iid('letters', q, a, b), kind='letters', pid=q,
                    gold=to_dev(g_old), gen=to_dev(a),
                    before=to_dev(' '.join(gold_acc[max(0, j1 - 4):j1])),
                    after=to_dev(' '.join(gold_acc[j2:j2 + 4])),
                    pada=p_old, gold_old=to_dev(g_old), pada_old=p_old,
                    pada_new=p_old, gold_new=to_dev(g_old), note=''))
    return out


def render_marks(gslp, ws, we, gv, marks, idxs):
    """Gold word letters with the predicted marks."""
    word = gslp[ws:we]
    base = re.sub('[' + re.escape(ACCS) + ']', '', word)
    # positions of vowels in base
    out, vi = [], 0
    vpos = [m.start() for m in re.finditer('[' + AP.AC.VOWELS + ']', base)]
    ins = {}
    for k, p in zip(idxs, vpos):
        mk = marks[k]
        if mk == '^' and '"' in gv[k][3]:
            mk = '"'
        q = p + 1
        while q < len(base) and base[q] in 'MH#$!':
            q += 1
        ins[q] = ins.get(q, '') + mk
    for i, c in enumerate(base):
        out.append(ins.get(i, ''))
        out.append(c)
    out.append(ins.get(len(base), ''))
    return ''.join(out)


SUGGEST = {'मा॒': 'मा', 'एति॑': 'ए॒ति॒'}


def svara_items(pada, gold, anus):
    out = []
    for anu, pids in anus.items():
        R = AP.analyse_anuvaka(pids, pada, gold)
        pv, gv, gslp, bounds = R['pv'], R['gv'], R['gslp'], R['bounds']
        pred, why, src, marks = R['pred'], R['why'], R['src'], R['marks']
        words = OrderedDict()
        for k, g in enumerate(gv):
            if pred[k] is None or AP.norm_mark(g[3]) == marks[k]:
                continue
            ws = max((m.end() for m in WORDSEP.finditer(gslp, 0, g[2])), default=0)
            m2 = WORDSEP.search(gslp, g[2])
            we = m2.start() if m2 else len(gslp)
            words.setdefault((ws, we), []).append(k)
        for (ws, we), ks in words.items():
            q = pids[next(i for i, bd in enumerate(bounds) if ws < bd)]
            idxs = [k for k, g in enumerate(gv) if ws <= g[2] < we]
            gen_w = render_marks(gslp, ws, we, gv, marks, idxs)
            # every pada word in the span, including those whose vowel merged away (अधि in
            # ए॒षोऽद्ध्यप॑थेनैति, इ॒व in मा॒तेवा᳚स्मा)
            toks, ss = [], [src[k] for k in idxs if src[k] is not None]
            for j in (range(min(ss), max(ss) + 1) if ss else []):
                if not toks or toks[-1] != pv[j][6]:
                    toks.append(pv[j][6])
            id_toks = []                       # the id keeps the older vowel-only word list, so decisions stay attached
            for k in idxs:
                if src[k] is not None and pv[src[k]][6] not in id_toks:
                    id_toks.append(pv[src[k]][6])
            rules = sorted({why[k] for k in ks if why[k]})
            p_old = ' । '.join(toks)
            p_new = ' । '.join(SUGGEST.get(t, t) for t in toks)
            g_old = to_dev(gslp[ws:we])
            pre = gslp[max(0, ws - 60):ws].split(' ')[-4:]
            post = gslp[we:we + 60].split(' ')[:4]
            out.append(dict(
                id=iid('svara', q, gslp[ws:we], ' । '.join(id_toks)), kind='svara', pid=q,
                gold=g_old, gen=to_dev(gen_w), before=to_dev(' '.join(pre)).strip(),
                after=to_dev(' '.join(post)).strip(), pada=p_old,
                gold_old=g_old, pada_old=p_old, pada_new=p_new, gold_new=g_old,
                note=('junction: ' + ', '.join(rules)) if rules else ''))
    return out


def main(out=None):
    pada, _, _ = T.load_pada()
    gold = T.load_gold()
    upto = tuple(map(int, os.environ.get('UPTO', '6.1').split('.')))
    anus = OrderedDict()
    for pid in pada:
        if tuple(map(int, pid.split('.')))[:len(upto)] < upto:
            anus.setdefault(pid.rsplit('.', 1)[0], []).append(pid)
    items = letter_items(pada, gold, anus) + svara_items(pada, gold, anus)
    exc = set()
    fx = os.path.join(T.ROOT, 'kandas-pada', 'exceptions.tsv')
    if os.path.exists(fx):
        for ln in open(fx, encoding='utf-8').read().split('\n')[1:]:
            if ln.strip():
                c = ln.split('\t')
                exc.add((c[0], c[1]))
    items = [it for it in items if (it['pid'], it['gold']) not in exc]   # then run triage.py
    refs = T.prashna_refs(pada)
    for it in items:
        it['ref'] = refs[it['pid']]
    key = lambda it: (tuple(map(int, it['pid'].split('.'))), it['kind'] != 'letters')
    items.sort(key=key)
    npan = OrderedDict()
    for pids in anus.values():
        for q in pids:
            pr = '.'.join(q.split('.')[:2])
            npan[pr] = npan.get(pr, 0) + 1
    data = dict(generated=time.strftime('%Y-%m-%d %H:%M'), panchashats=npan, items=items)
    out = out or os.path.join(T.ROOT, 'kandas-pada', 'review', 'items.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('{"generated": %s, "panchashats": %s, "items": [\n' % (
            json.dumps(data['generated']), json.dumps(npan)))
        fh.write(',\n'.join(json.dumps(it, ensure_ascii=False) for it in items))
        fh.write('\n]}\n')
    from collections import Counter
    print(len(items), 'items', Counter(it['kind'] for it in items), '->', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
