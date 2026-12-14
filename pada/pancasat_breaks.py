"""Pañcāśat breaks: a word's own final consonant stays at the end (user, 2026-12-13).

A break that falls inside a saṃhitā word is written X-~(n) and the next pañcāśat goes on from
there. A half consonant made by the sandhi may open the next pañcāśat (करो॒-~ | त्यनु॑: ति + अ →
त्य). The final consonant of the pada word that ends the pañcāśat may not: it stays at the end, in
its sandhi form (तस्मा᳚-~ | च्च॒रुः is written तस्मा᳚च्-~ | च॒रुः).

The hyphen goes only where the end is no longer the pada word: it is dropped only when the end
is spelled as in the pada, or with त् → द् (रिष्या॒द्~ | यद्वा॒, अ॒स्मिन्न्~ | अना॑तुरम्); a visarga
turned र्/स्/श्, त् turned न्/थ्/च्/ज्, न् turned ञ्, प् turned फ् keep it (स्फ्यश्-~ | च॑).
A final न् that the saṃhitā joins to the next word (न्न before a vowel, न्प्र, ँल्ल) also opens the next
pañcāśat (ता-~ | न्प्रेर॑य, अ॒स्मि-~ | न्नना॑तुरम्); न् kept apart before य/व/ह stays at the end.
A visarga turned श् or स् is the exception: it opens the next pañcāśat (य-~ | श्च॑र्षणीः, अ॒ग्ने-~ |
स्तेज॑सा). A visarga turned र् stays at the end (चक्षु॑र्-~ | दृꣳह): carried over it would become
the small mark on top of the next letter (the editor, 2026-12-13). ट् → ड् counts as the pada word,
like त् → द्. Flags: an end in श्/स्/ष् from a visarga; an end whose hyphen breaks the rule above.
Usage: python3 pada/pancasat_breaks.py [--apply]     (lists what it would change; --apply writes R0)
"""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import re,sys
SV='॒॑᳚'; MATRA={'ा':'आ','ि':'इ','ी':'ई','ु':'उ','ू':'ऊ','ृ':'ऋ','ॄ':'ॠ','े':'ए','ै':'ऐ','ो':'ओ','ौ':'औ'}
last={}
for l in open('kandas-pada/TaittiriyaSamhita-pada.tsv',encoding='utf-8'):
    f=l.rstrip('\n').split('\t')
    if len(f)<2 or not re.match(r'\d',f[0]): continue
    toks=[x.strip() for x in re.split(r'\s*।\s*',re.sub(r'\[.*?\]|॥','',f[1])) if x.strip() and not re.fullmatch(r'[\dA-Z]+',x.strip())]
    last[f[0]]=toks[-1].split(' ')[0]
def lastvowel(s):
    s=re.sub('['+SV+'\\\\-]|mbox\\{\\}','',s); s=re.sub('[ःंꣳ]$','',s); s=re.sub('(?:[क-ह]्)+$','',s)
    return s[-1] if s and s[-1] in MATRA else ('a' if s and 'क'<=s[-1]<='ह' else (s[-1] if s else ''))
def tailcount(w):
    w=re.sub('['+SV+']','',w)
    if w.endswith('ः'): return 1
    m=re.search('((?:[क-ह]्)+)$',w); return len(m.group(1))//2 if m else 0
p='kandas/TaittiriyaSamhita-Kandas.R0.tex'; b=open(p,'rb').read().decode()
edits=[]
for m in re.finditer(r'(\S+)-~\(([०-९]+)\)\\ip(\r\n(?:[^\r\n]*\r\n)*?%(\d+\.\d+\.\d+\.\d+)\r\n)(\S+)',b):
    end,num,mid,pid,first=m.groups()
    k,pp,a,n=map(int,pid.split('.'))
    prev=f'{k}.{pp}.{a}.{n-1}' if n>1 else max((x for x in last if x.startswith(f'{k}.{pp}.{a-1}.')),key=lambda s:int(s.split('.')[-1]),default=None)
    w=last.get(prev,'')
    need=tailcount(w)
    if not need or not re.match('[क-ह]['+SV+']*्',first) or re.search('्['+SV+']*$',end): continue
    fin=re.sub('['+SV+']','',w); fin='ः' if fin.endswith('ः') else re.search('([क-ह])्$',fin).group(1)
    OK={'त':'तदनचजलड','द':'तदनचजलड','न':'','ः':'र','म':'मं','ट':'टडण','क':'कगङ','प':'पबम'}.get(fin,fin)
    if first[0] not in OK: continue
    if lastvowel(end)!=lastvowel(w): continue          # the break is inside another word
    moved=''; rest=first
    while need and (mm:=re.match('([क-ह])(['+SV+']*)्(['+SV+']*)',rest)) and (not moved or mm.group(1)==moved[0]):
        moved+=mm.group(1)+'्'+mm.group(2)+mm.group(3); rest=rest[mm.end():]; need-=1
    if need and moved and (mm:=re.match('([क-ह])(['+''.join(MATRA)+']?)',rest)) and mm.group(1)==moved[-2]:
        moved+=mm.group(1)+'्'; v=mm.group(2); rest=(MATRA[v] if v else 'अ')+rest[mm.end():]; need-=1
    # the hyphen stays unless the end is the pada word as it is, or with त् → द्
    same = moved[:1] == fin or (fin == 'त' and moved[:1] == 'द')
    new_end,new_first=end+moved+('' if same else '-'),rest
    edits.append((m.start(),m.end(),f'{new_end}~({num})\\ip{mid}{new_first}',prev,f'{end}- | {first}',f'{new_end} | {new_first}'))
for e in edits: print(e[3],'  ',e[4][-30:],'  →  ',e[5][-34:])
print(len(edits))
if sys.argv[1:]==['--apply']:
    for s,e_,rep,*_ in sorted(edits,reverse=True): b=b[:s]+rep+b[e_:]
    open(p,'wb').write(b.encode())

# ---- checks ----
if sys.argv[1:]!=['--apply']:
    sys.path.insert(0, 'pada'); import tsdata as T
    pada,_,_=T.load_pada(); refs=T.prashna_refs(pada)
    SV='[॒॑᳚]'
    last={}
    for l in open('kandas-pada/TaittiriyaSamhita-pada.tsv',encoding='utf-8'):
        f=l.rstrip('\n').split('\t')
        if len(f)<2 or not re.match(r'\d',f[0]): continue
        toks=[x.strip() for x in re.split(r'\s*।\s*',re.sub(r'\[.*?\]|॥','',f[1])) if x.strip() and not re.fullmatch(r'[\dA-Z]+',x.strip())]
        last[f[0]]=toks[-1]
    def pada_final(tok):
        """the pada word's final, as consonant(s) with virāma or ः; '' when it ends in a vowel"""
        w=tok.split(' ')[-1].replace('-','') if ' ' in tok else tok
        w=re.sub(SV,'',w)
        if ' ' not in tok and re.search('(इ|ि)ति$',w):        # निरिति = निः इति, उदिति = उत्, समिति = सम्
            b=w[:-3] if w.endswith('इति') else w[:-3]+'्'
            if b.endswith('र्'): return 'ः'
            if b.endswith('्'): return b[-2:].replace('द्','त्')
            if b.endswith('र'): return 'ः'
            if b.endswith('द'): return 'त्'
            return '?'+b[-2:]
        if w.endswith('ः'): return 'ः'
        m=re.search('((?:[क-ह]्)+)$',w); return m.group(1) if m else ''
    def end_final(e):
        e=re.sub(SV+r'|\\mbox\{\}','',e).rstrip('-')
        m=re.search('((?:[क-ह]्)+)$',e); return m.group(1) if m else ''
    t=open('kandas/TaittiriyaSamhita-Kandas.R0.tex',encoding='utf-8').read().replace('\r','')
    rows=[]
    for m in re.finditer(r'(\S+)~\(([०-९]+)\)\\ip',t):
        e=m.group(1); ef=end_final(e)
        if not ef: continue
        nx=re.search(r'%(\d+\.\d+\.\d+\.\d+)\n(\S+)',t[m.end():m.end()+300])
        if not nx: continue
        pid=nx.group(1); k,p,a,n=map(int,pid.split('.'))
        prev=f'{k}.{p}.{a}.{n-1}' if n>1 else max((x for x in last if x.startswith(f'{k}.{p}.{a-1}.')),key=lambda s:int(s.split('.')[-1]),default=None)
        pf=pada_final(last.get(prev,''))
        for d in ('न्न्','ङ्ङ्'):                                                    # the pada writes अ॒स्मि॒न्न्, विष्वङ्ङ्: the word is अस्मिन्, विष्वङ्
            pf=pf.replace(d,d[:2]); ef=ef.replace(d,d[:2])
        same = ef==pf or (pf=='त्' and ef=='द्') or (pf=='ट्' and ef=='ड्')
        want='no hyphen' if same else 'hyphen'
        has='hyphen' if e.endswith('-') else 'no hyphen'
        rows.append((refs.get(prev,prev),e,nx.group(2),last.get(prev,''),pf,ef,want,has,m.start()))
    bad=[r for r in rows if r[6]!=r[7]]
    sh=[r for r in rows if re.search('[शसष]्$',r[5]) and r[4]=='ः']
    for r in sh: print(f'{r[0]:8} sibilant from a visarga at the end (it opens the next pañcāśat) | {r[1][-18:]} | {r[2][:12]}')
    # a final न् the saṃhitā joins to the next word opens the next pañcāśat (ता- | न्प्रेर॑य, अ॒स्मि- | न्नना॑तुरम्,
    # अ॒स्मिँ- | ल्लो॒के); only न् kept apart (before य, व, ह) stays at the end (the editor, 2026-12-13)
    nn=[r for r in rows if r[4]!='त्' and r[5].endswith('न्') and (r[5].endswith('न्न्') or re.sub(SV,'',r[2])[:1] not in 'यवह')]
    for r in nn: print(f'{r[0]:8} न् at the end, joined to the next word (it opens the next pañcāśat) | {r[1][-18:]} | {r[2][:12]}')
    print(len(rows),'consonant-final ends;',len(bad),'with the hyphen against the rule;',len(sh),'ending in a sibilant from a visarga;',len(nn),'with a joined न् at the end')
    for r in bad: print(f'{r[0]:8} now {r[7]:9} → {r[6]:9} | {r[1][-18:]} | {r[2][:12]} || pada {r[3]}  ({r[4]} vs {r[5]})')


    # vowel-final ends (the editor, 2026-12-13): an end that is not the pada word is marked: `-` where the
    # saṃhitā joins the words (नो॒- | ऽद्य), `~-` where it keeps a space (रु॒द्रो~- | वै, वा~- | ए॒ष).
    def nrm(s): return re.sub(SV+r'|\\mbox\{\}|\\-|[{}\\]','',s)
    vrows=[]
    for m in re.finditer(r'(\S+?)(~-|-)?~\(([०-९]+)\)\\ip',t):
        e,mark=m.group(1),m.group(2) or ''
        if re.search('[।॥]$',e): continue
        nx=re.search(r'%(\d+\.\d+\.\d+\.\d+)\n(\S+)',t[m.end():m.end()+300])
        if not nx: continue
        pid=nx.group(1); k,p,a,n=map(int,pid.split('.'))
        if n==1: continue
        prev=f'{k}.{p}.{a}.{n-1}'; tok=last.get(prev,'')
        pw=nrm(tok.split(' ')[-1].replace('-','')) if ' ' in tok else nrm(tok)
        ew=re.split('ऽ',nrm(e).split(' ')[-1])[-1]; nx2=nrm(nx.group(2))
        if not ew or ew.endswith('्') or ew.endswith('ः'): continue
        changed=(pw.endswith('ः') and not ew.endswith('ं')) or (pw.endswith('ै') and ew.endswith('ा')) \
                or (pw.endswith('े') and len(pw)>1 and ew.endswith(pw[-2]))
        if nx2.startswith('ऽ'): want='-' if changed or mark else ''
        elif changed: want='~-' if mark!='-' or nx2[:1] in 'अआइईउऊऋएऐओऔ' else '-'
        else: continue
        if mark!=want: vrows.append((refs.get(prev,prev),e,mark,want,nx.group(2)))
    for r in vrows: print(f'{r[0]:8} vowel end marked {r[2] or "nothing"!r} → {r[3]!r} | {r[1][-16:]} | {r[4][:12]}')
    print(len(vrows),'vowel-final ends marked against the rule')
