"""Group the pada-vs-saṃhitā disagreements by pattern, to decide each pattern once (the editor, 2026-12-13).

Usage: UPTO=8 python3 pada/review_export.py /tmp/items.json        (all kāṇḍas)
       python3 pada/pattern_export.py /tmp/items.json OUT.json [DECIDED.jsonl]

svara cards: grouped by which mark changed into which, in which syllable of the word, and the
             mark the pada itself has on that syllable (the rebuild's rule gaps show up as big groups);
letters cards: grouped by the letters that differ.
DECIDED.jsonl (id per line, from the old review page) drops cards already decided there.
"""
import collections, difflib, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import accent as AC
from translit import to_slp

NAME = {'_': 'anudātta ॒', '^': 'svarita ॑', 'D': 'dīrgha svarita ᳚', '-': 'no mark'}
POS = {'first': 'first syllable', 'last': 'last syllable', 'mid': 'a middle syllable'}
MK = '॒॑᳚'


def marks(w):
    out = []
    for v in AC.vowels_marks(to_slp(w)):
        m = v[1]
        out.append('D' if '"' in m else '^' if '^' in m else '_' if '_' in m else '-')
    return out


def pada_mark(pada, where):
    ws = [w for w in pada.split(' । ') if w.strip()]
    if not ws:
        return '?'
    w = ws[-1].split(' ')[-1] if where == 'last' else ws[0].split(' ')[0]
    ms = marks(w)
    return (ms[-1] if where == 'last' else ms[0]) if ms else '?'


def svara_key(it):
    G, N = marks(it['gold']), marks(it['gen'])
    if len(G) != len(N):
        return 'other', 'The saṃhitā and the rebuild split the words into different syllables'
    pos = lambda i: 'last' if i == len(G) - 1 else 'first' if i == 0 else 'mid'
    d = [i for i in range(len(G)) if G[i] != N[i]]
    parts, key = [], []
    for i in d:
        p = pos(i)
        pm = pada_mark(it['pada'], p) if p in ('first', 'last') else ''
        key.append('%s:%s>%s%s' % (p, N[i], G[i], '|p' + pm if pm else ''))
        parts.append('%s: saṃhitā %s, rebuild %s%s' % (POS[p], NAME[G[i]], NAME[N[i]],
                     '; the pada has %s' % NAME.get(pm, pm) if pm else ''))
    return ' '.join(key), '. '.join(parts)


def letters_key(it):
    a, b = re.sub('[' + MK + ']', '', it['gen']), re.sub('[' + MK + ']', '', it['gold'])
    ops = ['%s → %s' % (a[i1:i2] or '∅', b[j1:j2] or '∅')
           for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != 'equal']
    k = ', '.join(ops)
    return 'L:' + k, 'Letters, rebuild → saṃhitā: ' + k


def main(src, out, decided=None):
    items = json.load(open(src, encoding='utf-8'))['items']
    done = set()
    if decided:
        done = {json.loads(l)['id'] for l in open(decided, encoding='utf-8') if l.strip()}
    groups = collections.OrderedDict()
    for it in items:
        if it['id'] in done:
            continue
        key, title = (svara_key if it['kind'] == 'svara' else letters_key)(it)
        g = groups.setdefault(key, {'kind': it['kind'], 'key': key, 'title': title, 'cards': []})
        g['cards'].append({k: it[k] for k in ('id', 'ref', 'pid', 'before', 'gold', 'gen', 'after', 'pada')})
    gs = sorted(groups.values(), key=lambda g: (g['kind'] != 'svara', -len(g['cards']), g['key']))
    for g in gs:
        g['id'] = g['kind'][0] + hashlib.sha1(g['key'].encode()).hexdigest()[:10]
        g['n'] = len(g['cards'])
    json.dump({'groups': gs}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(gs), 'groups,', sum(g['n'] for g in gs), 'cards ->', out)


if __name__ == '__main__':
    main(*sys.argv[1:4])
