"""Typeset sample: a prashna of the gold samhita with its pada as a same-page apparatus.

Usage: make_sample.py K P   -> kandas-pada/sample/pada-K-P.tex (input by PadaSample.tex)
Each panchashat's pada goes into a bigfoot 'P' note anchored where the panchashat starts.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import padastyle as P

DIG = str.maketrans('0123456789', '०१२३४५६७८९')


def pada_tex(rec, ref=None):
    toks = []
    for vi, v in enumerate(rec['vakyas']):
        for t in v:
            toks.append('॥' if t == '||' else P.style(t))
    s = ' । '.join(toks)
    s = s.replace(' । ॥ । ', ' ॥ ').replace(' । ॥', ' ॥')
    s = re.sub(r'(\S)-(\S)', r'\1-\\allowbreak{}\2', s)       # compound hyphen: keep, allow a break
    s = s.replace(' । ', '। ').replace(' ॥', '॥')                    # daṇḍa attached to the word
    ser = f' ({str(rec["serial"]).translate(DIG)})' if rec.get('serial') else ''
    num = ref or rec['id']
    return f'\\padanum{{{num}}}~{s}{ser}'


def main(k, p):
    pada, _, _ = T.load_pada()
    refs = T.prashna_refs(pada)
    src = open(os.path.join(T.KANDAS, f'TaittiriyaSamhita-{k}-{p}.tex'), encoding='utf-8').read().split('\n')
    out, pend = [], None
    for line in src:
        m = re.match(r'^%(\d+\.\d+\.\d+\.\d+)\s*$', line)
        if m:
            pend = m.group(1)
            out.append(line)
            continue
        if pend and line.strip() and not line.startswith('%'):
            if pend in pada:
                line = '\\footnotetextP{' + pada_tex(pada[pend], refs[pend]) + '}' + line
            pend = None
        out.append(line)
    dst = os.path.join(T.ROOT, 'kandas-pada', 'sample', f'pada-{k}-{p}.tex')
    # the conjunct break is \mbox{} in TeX, as in the saṃhitā sources
    open(dst, 'w', encoding='utf-8').write('\n'.join(out).replace(P.ZWNJ, '\\mbox{}'))
    print(dst)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
