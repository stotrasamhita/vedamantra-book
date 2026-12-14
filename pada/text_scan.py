"""Scan TeX sources for junction, avagraha and spacing slips (the editor, 2026-12-14).

Usage: python3 pada/text_scan.py FILE...    e.g. ashtakas/TaittiriyaBrahmanam-Ashtakams.tex aranyakas/*.tex
Lists: a consonant left before a vowel across a space, ं before a vowel, a stray or misplaced ऽ
(आऽस्य, the R0 convention, is allowed), a visarga glued to a letter (often a compound: check),
daṇḍa spacing, double spaces, and a tally of spaced consonant junctions outside the anuvāka
summaries. न् before य/व/ह, द् before घ and ङ् before anything are kept apart on purpose.
ए/ओ before अ without ऽ is counted only: prakṛtibhāva is common and right.
"""
import re,sys,collections
SV='[॒॑᳚]*'
C='क-ह'
def clean(raw):
    t=re.sub(r'(?<!\\)%[^\n]*','',raw.replace('\r',''))
    t=re.sub(r'\[[^\]\n]*\]',lambda m:' '*len(m.group()),t)      # anuvāka summaries
    t=re.sub(r'\\mbox\{\}|\\-','',t)
    return t
CHK={
 'consonant then space then vowel': r'(?<!\(१\))[क-ह]्'+SV+r' +[अ-औ]',   # after a pluta (स्वा(१)म् अ॒हम्) it stays apart
 'anusvāra then space then vowel': r'ं'+SV+r' +[अ-औ]',
 'avagraha after a space': r'\sऽ',
 'avagraha not after ए/ओ/आ/ऽ': r'[^ेोाआएओऽ॒॑᳚\s)]'+r'ऽ',
 'ओ/ए then space then अ (missing ऽ?)': r'[ेो]'+SV+r' +अ(?![॒॑᳚]*[ािीुूृेैोौ])',
 'visarga glued to a letter': r'ः'+SV+r'[क-हअ-औ]',
 'space before a daṇḍa': r' +[।॥]',
 'daṇḍa glued to the next word': r'[।॥][क-हअ-औ]',
 'double space': r'[ऀ-ॿ]  +[ऀ-ॿ]',
 'virāma at the end of a line before a consonant line': r'[क-ह]्'+SV+r'\n[क-ह]',
}
def scan(p):
    t=clean(open(p,encoding='utf-8').read())
    res={}
    for k,pat in CHK.items():
        ms=list(re.finditer(pat,t))
        res[k]=[(t.count('\n',0,m.start())+1,t[max(0,m.start()-18):m.end()+10].replace('\n','¶')) for m in ms]
    # spaced consonant junctions, by pair
    sp=collections.Counter(); jn=collections.Counter(); ex=collections.defaultdict(list)
    for m in re.finditer(r'([क-ह])्'+SV+r' +([क-ह])',t):
        if m.group(1)=='न' and m.group(2) in 'यवह' or m.group(1)=='द' and m.group(2)=='घ' or m.group(1)=='ङ': continue
        k=m.group(1)+'् '+m.group(2); sp[k]+=1
        if len(ex[k])<3: ex[k].append((t.count('\n',0,m.start())+1,t[max(0,m.start()-15):m.end()+8].replace('\n','¶')))
    return res,sp,ex
if __name__=='__main__':
    tot=collections.Counter(); allsp=collections.Counter(); allex=collections.defaultdict(list)
    for p in sys.argv[1:]:
        res,sp,ex=scan(p)
        for k,v in res.items():
            tot[k]+=len(v)
            for ln,s in v[:4]: print(f'{k:45} {p.split("/")[-1]}:{ln}  {s}')
        allsp.update(sp)
        for k,v in ex.items(): allex[k]+= [(p.split('/')[-1],)+x for x in v]
    print('\nTOTALS'); [print(f'{v:5} {k}') for k,v in tot.items()]
    print('\nSPACED CONSONANT JUNCTIONS'); [print(f'{v:5} {k}  e.g. {allex[k][:2]}') for k,v in allsp.most_common()]
