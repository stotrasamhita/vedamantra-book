"""Compare the saṃhitā of TS 4.5 (kandas/TaittiriyaSamhita-4-5.tex) with the recitation text
mantras/RudraPrashnah.tex, word by word.  Additions of the recitation (invocations, closing mantras)
come out as insertions and are listed separately; the rest are classified as letters / svara / spacing.

Usage: rudraprashna.py   -> kandas-pada/build/rudraprashna-vs-gold.tsv
"""
import difflib, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T

SRC = os.path.join(T.ROOT, 'mantras', 'RudraPrashnah.tex')
ACC = '\u0951\u0952\u1cda'


def norm_text(s):
    s = re.sub(r'\\centerline\{[^}]*\}', ' ', s)
    s = s.replace('\\-', '').replace('\\\\', ' ').replace('\u200c', '').replace('\u200d', '')
    s = s.replace('\\mbox{}', '')               # a conjunct break, not a word break
    s = re.sub(r'\\[a-zA-Z]+\*?(\{[^}]*\})?', ' ', s)
    s = re.sub(r'%.*', ' ', s)
    s = re.sub(r'\(ऋक्\)|~?\([०-९]+\)|॥[०-९]+॥', ' ', s)
    s = re.sub(r'[।॥,~{}]', ' ', s)
    return s.split()


def plain(w):
    return re.sub('[' + ACC + 'ऽ]', '', w)


def kind(a, b):
    if a.replace(' ', '') == b.replace(' ', ''):
        return 'spacing'
    if re.sub('[ ऽ]', '', a) == re.sub('[ ऽ]', '', b):
        return 'avagraha'
    if re.sub('[ ऽ॒]', '', a) == re.sub('[ ऽ॒]', '', b) and 'ऽ' in b:
        return 'avagraha'
    if plain(a).replace(' ', '') == plain(b).replace(' ', ''):
        return 'svara'
    return 'letters'


def main():
    gold = T.load_gold()
    pids = [q for q in gold if q.startswith('4.5.')]
    gw, gpid = [], []
    for q in pids:
        for w in norm_text(gold[q]['text']):
            if gw and gw[-1].endswith('-'):          # word split across a panchāśat end
                gw[-1] = gw[-1][:-1] + w
                continue
            gw.append(w); gpid.append(q)
    lines = open(SRC, encoding='utf-8').read().split('\n')
    body = '\n'.join(l for l in lines if not l.startswith('%'))
    rw = norm_text(body)
    # compare on accentless letters first, so a svara slip does not break the alignment
    sm = difflib.SequenceMatcher(None, [plain(w) for w in gw], [plain(w) for w in rw], autojunk=False)
    rows, cnt, ins = [], Counter(), []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            for i, j in zip(range(i1, i2), range(j1, j2)):
                if gw[i] != rw[j]:
                    rows.append((gpid[i], kind(gw[i], rw[j]), gw[i], rw[j], ' '.join(gw[max(0, i - 3):i]), ' '.join(gw[i + 1:i + 4])))
            continue
        if op == 'insert' and (j2 - j1 > 6 or i1 in (0, len(gw))):
            ins.append(' '.join(rw[j1:j2])[:120] + (' …' if j2 - j1 > 12 else ''))
            continue
        a, b = ' '.join(gw[i1:i2]), ' '.join(rw[j1:j2])
        if op == 'delete' and i2 - i1 > 6:
            rows.append((gpid[i1], 'missing in Rudraprashna', a[:200], '', '', ''))
            continue
        q = gpid[min(i1, len(gpid) - 1)]
        rows.append((q, kind(a, b), a, b, ' '.join(gw[max(0, i1 - 3):i1]), ' '.join(gw[i2:i2 + 3])))
    for r in rows:
        cnt[r[1]] += 1
    print('gold words', len(gw), 'Rudraprashna words', len(rw))
    print(cnt)
    out = os.path.join(T.ROOT, 'kandas-pada', 'build', 'rudraprashna-vs-gold.tsv')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('id\tkind\tsaṃhitā (kandas)\tRudraprashna\tbefore\tafter\n')
        for r in rows:
            fh.write('\t'.join(r) + '\n')
    print('additions in the recitation:')
    for x in ins:
        print('   ', x)
    return rows


if __name__ == '__main__':
    for r in main():
        print(f'{r[0]:9s} {r[1]:8s} {r[4][-30:]:>30s} [{r[2]} | {r[3]}] {r[5][:30]}')
