"""Triage helper: show generated vs gold (and the pada) around each diff of a panchashat.
Usage: show.py PID [PID...]   (uses default choices, i.e. no gold-optimisation)"""
import difflib, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import validate as V
from translit import to_dev

pada, _, _ = T.load_pada()
gold = T.load_gold()
want = sys.argv[1:]
anus = {p.rsplit('.', 1)[0] for p in want}
sub = {k: v for k, v in pada.items() if k.rsplit('.', 1)[0] in anus}
goldn = {k: V.norm(V.gold_slp(gold[k]['text']), 1) for k in sub}
items = [it for r in sub.values() for it in V.items_of(r)]
gen, _, chosen, _ = V.optimise(items, goldn)
for pid in want:
    a = V.norm(gen.get(pid, ''), 2)
    b = V.norm(V.gold_slp(gold[pid]['text']), 2)
    print('=' * 30, pid)
    wa, wb = a.split(), b.split()
    sm = difflib.SequenceMatcher(None, wa, wb, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        if V.norm(' '.join(wa[i1:i2]), 1) == V.norm(' '.join(wb[j1:j2]), 1):
            continue
        print('  gen : ' + to_dev(' '.join(wa[max(0, i1-3):i2+3])))
        print('  gold: ' + to_dev(' '.join(wb[max(0, j1-3):j2+3])))
    print('  pada: ' + pada[pid]['text'][:3000])
