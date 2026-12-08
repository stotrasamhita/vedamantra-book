"""Apply review decisions (exported from the review page's db) to the sources.

Usage: apply_decisions.py DECISIONS.jsonl [ITEMS.json]   (ITEMS: the page's items, for context;
       default kandas-pada/review/items.json, the junction check's is kandas-pada/junctions/items.json)
  each line: {"id": ..., "data": {pid, verdict, pada_old, pada_new, gold_old, gold_new, note, applied}}
fix-pada / fix-both  -> edits of the pada text in kandas-pada/TaittiriyaSamhita-pada.tsv (the only pada source)
fix-gold / fix-both  -> edit of the panchashat block in kandas/TaittiriyaSamhita-Kandas.R0.tex,
                        then clean_text.py + splitPrashnas.sh regenerate the praśna files
Prints the ids applied (to be marked applied in the db) and anything that needs a hand edit.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T


def pada_edits(text, old, new):
    """Minimal unique (old, new) substring pairs turning token list old into new within text."""
    ot, nt = old.split(' । '), new.split(' । ')
    if len(ot) != len(nt):
        o, n = old, new
        return [(o, n)] if text.count(o) == 1 else None
    out = []
    for k, (o, n) in enumerate(zip(ot, nt)):
        if o == n:
            continue
        cands = [(f' {o} ', f' {n} ')]
        if k > 0:
            cands.append((f'{ot[k-1]} । {o} ', f'{ot[k-1]} । {n} '))
        if k + 1 < len(ot):
            cands.append((f' {o} । {ot[k+1]}', f' {n} । {ot[k+1]}'))
        if 0 < k < len(ot) - 1:
            cands.append((f'{ot[k-1]} । {o} । {ot[k+1]}', f'{ot[k-1]} । {n} । {ot[k+1]}'))
        hit = next(((a, b) for a, b in cands if text.count(a) == 1), None)
        if not hit:
            return None
        out.append(hit)
        text = text.replace(hit[0], hit[1], 1)
    return out


CTX = {}
R0 = os.path.join(T.KANDAS, 'TaittiriyaSamhita-Kandas.R0.tex')


def gold_edit(pid, old, new, before=''):
    """Edit the master saṃhitā (TaittiriyaSamhita-Kandas.R0.tex, CRLF kept) inside the %pid block.
    Run regenerate_gold() afterwards: clean_text.py + splitPrashnas.sh rebuild the praśna files."""
    src = open(R0, 'rb').read().decode('utf-8')
    m = re.search(r'^%' + re.escape(pid) + r'\s*$', src, re.M)
    if not m:
        return f'no block %{pid} in R0'
    nxt = re.compile(r'^%\d+\.\d+\.\d+\.\d+\s*$', re.M).search(src, m.end())
    end = nxt.start() if nxt else len(src)
    block = src[m.end():end]
    # the review shows words without TeX: allow \- breaks, ZWJ/ZWNJ and spaces around daṇḍas
    soft = r'(?:\\-|\\mbox\{\}|\u200c|\u200d)*'
    pat = ''
    for ch in old.strip():
        if ch == ' ':
            pat += r'\s*'
        elif ch in '।॥':
            pat += r'\s*' + ch
        else:
            pat += re.escape(ch) + soft
    hits = list(re.finditer(pat, block))
    if len(hits) > 1 and before:
        # pick the occurrence whose preceding text ends like the card's context
        key = re.sub(r'[\s\u0951\u0952\u1cdaऽ।॥\\\-{}a-z]', '', before)[-6:]
        near = [h for h in hits if re.sub(r'[\s\u0951\u0952\u1cdaऽ।॥\\\-{}a-z]', '', block[:h.start()]).endswith(key)]
        if len(near) == 1:
            hits = near
    if len(hits) != 1:
        return f'"{old}" occurs {len(hits)}× in the block'
    h = hits[0]
    rep = re.sub(r'\s+([।॥])', r'\1', new.strip())
    if rep[-1:] in '।॥' and old.strip()[-1:] not in '।॥' and re.match(r'\s*[।॥]', block[h.end():]):
        rep = rep[:-1]                     # the daṇḍa is already there
    if '\\-' not in rep:                 # R0 writes avagraha as \-ऽ and \-ऽऽ\-
        rep = re.sub('((?:ऽ[\u0951\u0952\u1cda]*)+)',
                     lambda m: '\\-' + m.group(1) + ('\\-' if m.group(1).count('ऽ') > 1 else ''), rep)
    src = src[:m.end()] + block[:h.start()] + rep + block[h.end():] + src[end:]
    open(R0, 'wb').write(src.encode('utf-8'))
    return None


def regenerate_gold():
    import subprocess
    subprocess.run(['python3', 'clean_text.py'], cwd=T.KANDAS, check=True)
    subprocess.run(['bash', 'splitPrashnas.sh'], cwd=T.KANDAS, check=True, stdout=subprocess.DEVNULL)


def main(path, items_path=None):
    global CTX
    try:
        CTX = {i['id']: i.get('before', '') for i in
               json.load(open(items_path or os.path.join(T.ROOT, 'kandas-pada', 'review', 'items.json'), encoding='utf-8'))['items']}
    except OSError:
        CTX = {}
    pada, _, _ = T.load_pada()
    decs = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    applied, manual, rows = [], [], []
    for d in decs:
        v = d['data']
        if v.get('applied') or v.get('verdict') not in ('fix-pada', 'fix-gold', 'fix-both', 'no-change'):
            continue
        if CTX and d['id'] not in CTX:
            # the check no longer raises this card (it was a false alarm): nothing to apply
            manual.append((d['id'], 'withdrawn', v.get('gold_old', ''), v.get('gold_new', '') + '  [card withdrawn]'))
            continue
        pid, ok = v['pid'], True
        if v['verdict'] in ('fix-pada', 'fix-both') and v['pada_new'] != v['pada_old']:
            ed = pada_edits(pada[pid]['text'], v['pada_old'], v['pada_new'])
            if ed is None:
                manual.append((d['id'], 'pada', v['pada_old'], v['pada_new']))
                ok = False
            else:
                for a, b in ed:
                    err = T.edit_pada(pid, a, b)
                    if err:
                        manual.append((d['id'], 'pada', a, b + '  [' + err + ']'))
                        ok = False
                    else:
                        rows.append((pid, a, b))
        if v['verdict'] in ('fix-gold', 'fix-both') and v['gold_new'] != v['gold_old']:
            err = gold_edit(pid, v['gold_old'], v['gold_new'], CTX.get(d['id'], ''))
            if err:
                manual.append((d['id'], 'gold', v['gold_old'], v['gold_new'] + '  [' + err + ']'))
                ok = False
        if ok:
            applied.append(d['id'])
    if any(d['data'].get('verdict') in ('fix-gold', 'fix-both') for d in decs):
        regenerate_gold()
    print(json.dumps({'applied': applied, 'pada_edits': len(rows), 'manual': manual},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
