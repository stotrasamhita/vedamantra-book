"""Phase 0: load, normalise, parse; sanity-check pada against gold. Writes kandas-pada/build/."""
import os, re, sys, unicodedata
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
from padatoken import parse_token

out = os.path.join(T.ROOT, 'kandas-pada', 'build'); os.makedirs(out, exist_ok=True)
pada, issues, fixlog = T.load_pada()
gold = T.load_gold()
print('pada panchashats', len(pada), '| gold panchashats', len(gold))
print('normalisation fixes:', fixlog)
print('load issues:', issues[:10], len(issues))
print('missing in pada:', [k for k in gold if k not in pada][:10])
print('missing in gold:', [k for k in pada if k not in gold][:10])

def letters(s):
    return re.sub(r'[^ऀ-ॿ꣰-ꣿ]|[।॥॒॑ऽ०-९]', '', s)

bad_serial, ratios = [], []
for k, p in pada.items():
    g = gold.get(k)
    if not g: continue
    if p['serial'] != g['serial']:
        bad_serial.append((k, p['serial'], g['serial']))
    # headwords only (drop "iti ..." analyses) for length comparison
    words = [parse_token(t)['head'] for v in p['vakyas'] for t in v]
    lp, lg = len(letters(''.join(words))), len(letters(g['text']))
    ratios.append((lp / max(lg, 1), k, lp, lg))
print('serial mismatches:', len(bad_serial), bad_serial[:15])
ratios.sort()
print('lowest length ratios pada/gold:', [(round(r,2),k) for r,k,_,_ in ratios[:12]])
print('highest:', [(round(r,2),k) for r,k,_,_ in ratios[-12:]])
chars = Counter(''.join(p['text'] for p in pada.values()))
odd = {c: n for c, n in chars.items() if not ('ऀ' <= c <= 'ॿ' or c in ' -()[]0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZꣳꣴ')}
print('remaining odd chars:', {f'{hex(ord(c))} {unicodedata.name(c,"?")}': n for c, n in odd.items()})
T.dump_json(list(pada.values()), os.path.join(out, 'pada.json'))
T.dump_json(list(gold.values()), os.path.join(out, 'gold.json'))
