"""Pañcāśat breaks: a word's own final consonant stays at the end (user, 2026-12-13).

A break that falls inside a saṃhitā word is written X-~(n) and the next pañcāśat goes on from
there. A half consonant made by the sandhi may open the next pañcāśat (करो॒-~ | त्यनु॑: ति + अ →
त्य). The final consonant of the pada word that ends the pañcāśat may not: तस्मा᳚-~ | च्च॒रुः is
written तस्मा᳚च्~ | च॒रुः (its sandhi form, no hyphen), अ॒स्मि-~ | न्नना॑तुरम् is अ॒स्मिन्न्~ | अना॑तुरम्.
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
    OK={'त':'तदनचजलड','द':'तदनचजलड','न':'नञणं','ः':'सशषर','म':'मं','ट':'टडण','क':'कगङ','प':'पबम'}.get(fin,fin)
    if first[0] not in OK: continue
    if lastvowel(end)!=lastvowel(w): continue          # the break is inside another word
    moved=''; rest=first
    while need and (mm:=re.match('([क-ह])(['+SV+']*)्(['+SV+']*)',rest)) and (not moved or mm.group(1)==moved[0]):
        moved+=mm.group(1)+'्'+mm.group(2)+mm.group(3); rest=rest[mm.end():]; need-=1
    if need and moved and (mm:=re.match('([क-ह])(['+''.join(MATRA)+']?)',rest)) and mm.group(1)==moved[-2]:
        moved+=mm.group(1)+'्'; v=mm.group(2); rest=(MATRA[v] if v else 'अ')+rest[mm.end():]; need-=1
    new_end,new_first=end+moved,rest
    edits.append((m.start(),m.end(),f'{new_end}~({num})\\ip{mid}{new_first}',prev,f'{end}- | {first}',f'{new_end} | {new_first}'))
for e in edits: print(e[3],'  ',e[4][-30:],'  →  ',e[5][-34:])
print(len(edits))
if sys.argv[1:]==['--apply']:
    for s,e_,rep,*_ in sorted(edits,reverse=True): b=b[:s]+rep+b[e_:]
    open(p,'wb').write(b.encode())
