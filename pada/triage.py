"""Triage the review items (kandas-pada/review/items.json, in place): which look like saṃhitā
mistakes, which look like a rule still to be found, which look like pada mistakes.

Evidence (none of it from the pada itself):
  corpus   how often the saṃhitā's form and the rebuilt form occur elsewhere in the saṃhitā (TS 1–5)
  slip     a svara mark sits one syllable off from where the pada puts it (ग्रा॒मे॑ for ग्रामे॑)
  recur    the same word changes the same way in many places -> probably a rule, not a slip

Fields added: triage ('samhita' | 'rule' | 'pada' | 'open'), why (text), rank (sort key), sig, sig_n.
"""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import accent as AC
from translit import to_slp, to_dev
from review_export import gold_words

ITEMS = os.path.join(T.ROOT, 'kandas-pada', 'review', 'items.json')
MARKS = '॒॑᳚'


def plain(w):
    return re.sub('[' + MARKS + 'ऽ]', '', w)


def marks(w):
    return [AC.vowels_marks(to_slp(x)) for x in [w]][0]


def mark_seq(w):
    out = []
    for v in AC.vowels_marks(to_slp(w)):
        m = v[1].replace('"', '^')
        out.append('^' if '^' in m else '_' if '_' in m else '')
    return out


def is_slip(g, n):
    G, N = mark_seq(g), mark_seq(n)
    if len(G) != len(N):
        return False
    d = [i for i in range(len(G)) if G[i] != N[i]]
    return len(d) == 2 and d[1] == d[0] + 1 and G[d[0]] == N[d[1]] and G[d[1]] == N[d[0]]


def suggest(g, n):
    """The saṃhitā word with the rebuilt letters: letters that differ are taken from n (which has no
    svara marks), the marks on unchanged letters are kept."""
    import difflib
    units = re.findall('[^' + MARKS + ']([' + MARKS + ']*)', g)
    chars = re.findall('([^' + MARKS + '])[' + MARKS + ']*', g)
    sm = difflib.SequenceMatcher(None, chars, list(n), autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            out += [c + m for c, m in zip(chars[i1:i2], units[i1:i2])]
        elif op in ('replace', 'insert'):
            out.append(n[j1:j2])
    return ''.join(out)


def main():
    data = json.load(open(ITEMS, encoding='utf-8'))
    gold = T.load_gold()
    acc, pl = Counter(), Counter()
    for q, r in gold.items():
        if tuple(map(int, q.split('.')[:2])) >= (6, 1):
            continue
        for w in gold_words(r['text']):
            if w == '।':
                continue
            d = to_dev(w)
            acc[d] += 1
            pl[plain(d)] += 1
    items = data['items']
    for it in items:
        g, n = it['gold'], it['gen']
        if it['kind'] == 'letters':
            pg, pn = plain(g), plain(n)
            sig = 'L|' + pg + '>' + pn
            cg, cn = pl[pg] if ' ' not in pg else 0, pl[pn] if ' ' not in pn else 0
        else:
            G, N = mark_seq(g), mark_seq(n)
            sig = 'S|' + plain(g) + '|' + ' '.join(f'{a or "-"}>{b or "-"}' for a, b in zip(N, G) if a != b)
            cg, cn = acc[g], acc[n]
        it['sig'], it['_c'] = sig, (cg, cn)
    sigc = Counter(it['sig'] for it in items)
    for it in items:
        cg, cn = it.pop('_c')
        it['sig_n'] = sigc[it['sig']]
        slip = it['kind'] == 'svara' and is_slip(it['gold'], it['gen'])
        why = []
        if it['sig_n'] >= 3:
            tri = 'rule'
            why.append(f'the same change occurs {it["sig_n"]}× — probably a rule or convention to find')
        elif (slip and cn > cg) or (cn >= 2 and cg <= 1 and it['gold'].strip() and it['gen'].strip()):
            # a mark one syllable off is as often the rebuild's mistake (a sandhi it reads
            # wrongly) as a slip in the saṃhitā: it counts only when the corpus backs the rebuild
            tri = 'samhita'
            if slip:
                why.append('a mark sits one syllable off from where the pada puts it')
            if cn >= 2 and cg <= 1:
                why.append(f'the saṃhitā’s form is found nowhere else in TS 1–5; the rebuilt form occurs {cn}×')
        elif cg >= 3 and cn == 0:
            tri = 'pada'
            why.append(f'the saṃhitā’s form occurs {cg}× in TS 1–5; the rebuilt form never')
        else:
            tri = 'open'
            why.append(f'in TS 1–5: saṃhitā’s form ×{cg}, rebuilt form ×{cn}')
        it['triage'], it['why'] = tri, '; '.join(why)
        it['gold_sug'] = it['gen'] if it['kind'] == 'svara' else suggest(it['gold'], it['gen'])
        strength = (3 if slip else 0) + min(cn, 9) - min(cg, 9)
        it['rank'] = {'samhita': 0, 'open': 1, 'rule': 2, 'pada': 3}[tri] * 100 - strength
    with open(ITEMS, 'w', encoding='utf-8') as fh:
        fh.write('{"generated": %s, "panchashats": %s, "items": [\n' % (
            json.dumps(data['generated']), json.dumps(data['panchashats'])))
        fh.write(',\n'.join(json.dumps(it, ensure_ascii=False) for it in items))
        fh.write('\n]}\n')
    c = Counter((it['triage'], it['kind']) for it in items)
    print(sorted(c.items()))
    return items


if __name__ == '__main__':
    items = main()
    for t in ('samhita', 'rule', 'pada'):
        print('==', t)
        for it in sorted([i for i in items if i['triage'] == t], key=lambda i: i['rank'])[:14]:
            print(f"  {it['ref']:8s} {it['kind']:7s} {it['gold']:22s} gen {it['gen']:22s} | {it['why'][:70]}")
