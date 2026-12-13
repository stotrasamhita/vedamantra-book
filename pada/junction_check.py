"""Check two saṃhitā conventions at every pada word junction (TS before UPTO, default 8: all seven kāṇḍas):

  anusvara  a pada word ending in म् before a consonant is written with anusvāra in the
            saṃhitā (तेषां॒ तद्भा॑ग॒धेयं॒), not as the nasal of the next consonant (तेषा॒न्तद्भा॑ग॒धेय॒न्);
  avagraha  a word-initial अ that is lost in sandhi (after ए/ओ, or merged into a long आ) is shown by
            ऽ (माऽघशꣳ॑सो, ते᳚ऽब्रुवन्); a lost word-initial आ by ऽऽ (नाऽऽर्ति॑म्); and every ऽ in the
            saṃhitā stands at such a junction.

Junctions are found by aligning the pada vowels with the saṃhitā's (accent_predict.analyse_anuvaka).
Writes kandas-pada/junctions/items.json.   Usage: [UPTO=6.1] junction_check.py  (UPTO=6.1: kāṇḍas 1–5 only)
"""
import hashlib, json, os, re, sys, time
from collections import OrderedDict, Counter
sys.path.insert(0, os.path.dirname(__file__))
import tsdata as T
import accent_predict as AP
import accent as AC
from translit import to_dev, to_slp

MARKS = '^_"'
VOW = AC.VOWELS
NASAL_OK = 'M#$'                    # anusvāra, ꣳ, ꣴ.  Not ँ: ँल्ल is right only after न् (ए॒ना॒न् → ए॒वैनाँ᳚ल्लो॒के);
                                    # after म् it is ं (ए॒ना॒म् → ए॒वैनां᳚ लो॒केभ्यः, 6.2.10.1; user, 2026-12-12)
STOP_CLASS = {**{c: 'k' for c in 'kKgGN'}, **{c: 'c' for c in 'cCjJY'}, **{c: 'ṭ' for c in 'wWqQR'},
              **{c: 't' for c in 'tTdDn'}, **{c: 'p' for c in 'pPbBm'}, **{c: 'y' for c in 'yrlv'},
              **{c: 'ś' for c in 'Szsh'}}
STATS = Counter()
AV = "(?:'[_^\"]*)+"
# cards the editor has seen and kept as they are
ACCEPTED = {('6.1.1.7', 'anudātta on ऽ'),    # सो᳚(१॒)ऽपो᳚(१॒)ऽभ्य॑म्रियत: leave as is (user, 2026-12-08)
            ('6.4.2.3', 'anudātta on ऽ')}    # the same words again (user, 2026-12-13)                 # an avagraha run, with any svara marks
OUT = os.path.join(T.ROOT, 'kandas-pada', 'junctions', 'items.json')


def strip(s):
    return re.sub('[' + re.escape(MARKS) + ']', '', s)


def tail_cons(w):
    """Consonants after the last vowel of an SLP word (marks dropped)."""
    m = re.search('[' + VOW + '][^' + VOW + ']*$', strip(w))
    return m.group(0)[1:] if m else strip(w)


def head_cons(w):
    m = re.match('[^' + VOW + ']*', strip(w))
    return m.group(0)


def word_at(gslp, pos):
    """(start, end) of the space-delimited saṃhitā word holding pos."""
    s = max((m.end() for m in re.finditer(r'[\s।॥]', gslp[:pos])), default=0)
    m = re.compile(r'[\s।॥]').search(gslp, pos)
    return s, (m.start() if m else len(gslp))


def ctx(gslp, s, e):
    pre = gslp[max(0, s - 80):s].split(' ')[-3:]
    post = gslp[e:e + 80].split(' ')[:3]
    return to_dev(' '.join(pre)).strip(), to_dev(gslp[s:e]), to_dev(' '.join(post)).strip()


def check(pids, pada, gold, refs):
    R = AP.analyse_anuvaka(pids, pada, gold)
    pv, gv, gslp, bounds, src = R['pv'], R['gv'], R['gslp'], R['bounds'], R['src']
    g_of = {i: k for k, i in enumerate(src) if i is not None}
    out, explained, merged_k = [], set(), set()

    def pid_at(pos):
        return pids[next((j for j, b in enumerate(bounds) if pos < b), len(pids) - 1)]

    def add(kind, why, pos_from, pos_to, toks, sub='', edit=None, more=()):
        """edit = (pos, length, replacement) in gslp: the intended correction, shown as gold_sug."""
        if (pid_at(pos_from), sub) in ACCEPTED:
            return
        s, _ = word_at(gslp, pos_from)
        _, e = word_at(gslp, max(pos_from, pos_to - 1))
        q = pid_at(pos_from)
        before, word, after = ctx(gslp, s, e)
        sug = ''
        if edit and s <= edit[0] <= e:
            p, n, rep = edit
            sug = to_dev(gslp[s:p] + rep + gslp[p + n:e])
        out.append(dict(kind=kind, sub=sub, pid=q, ref=refs[q], why=why, gold=word, gold_sug=sug,
                        before=before, after=after, pada=' । '.join(list(toks) + list(more)),
                        id_pada=' । '.join(toks)))

    def after_marks(p):
        while p < len(gslp) and gslp[p] in MARKS:
            p += 1
        return p

    for i in range(len(pv) - 1):
        a, b = pv[i], pv[i + 1]
        if a[2] == b[2]:
            continue                                     # not a word junction
        k1, k2 = g_of.get(i), g_of.get(i + 1)
        toks = [a[6]] if a[6] == b[6] else [a[6], b[6]]
        # --- anusvāra: word ending in म् before a consonant
        tc, hc = tail_cons(a[3]), head_cons(b[3])
        if tc == 'm' and hc and k1 is not None and k2 is not None and k2 > k1:
            j = gslp[gv[k1][2] + 1:gv[k2][2]]
            jp = strip(j)
            if not re.search('[।॥]', jp) and not any(c in jp for c in NASAL_OK):
                cls = STOP_CLASS.get(hc[0], '?')
                if strip(a[3]) == 'sam' and ' ' not in j:
                    sub = 'सम् joined to its verb'          # सम्भ॑रति: one word in the saṃhitā
                elif cls in 'yś':
                    sub = 'before a semivowel' if cls == 'y' else 'before a sibilant or h'
                else:
                    sub = 'between words'
                # the nasal (with anything up to the next word's consonants) becomes anusvāra, the
                # vowel's svara kept after it: तेषा॒न्तद् -> तेषां॒ तद्; सम्भ॑रति -> संभ॑रति (one word)
                p0 = after_marks(gv[k1][2] + 1)
                # the nasal counts only if the next word's own consonants follow it; otherwise the
                # saṃhitā has dropped म् altogether (ई म॒न्द्रासु॑ for ईं म॒न्द्रासु॑): anusvāra is added
                # and the next word's म stays
                # a svara written after the म् moves onto the anusvāra: हवम्᳚ म॒ -> हवं᳚ म॒
                nm = re.match(r"\s*[NYRnm]([" + re.escape(MARKS) + r"]*)\s*(?=" + re.escape(hc[0]) + ")", gslp[p0:gv[k2][2]])
                if not nm:
                    nm = re.match(r"\s*()", gslp[p0:gv[k2][2]])
                marks = gslp[gv[k1][2] + 1:p0] + nm.group(1)
                sep = ' '                          # सं भ॑रति too: a space after the anusvāra (user, 2026-12-08)
                edit = (gv[k1][2] + 1, p0 - gv[k1][2] - 1 + nm.end(), 'M' + marks + sep)
                add('anusvara', f'pada {to_dev(a[3])} + {to_dev(b[3])} & the saṃhitā has “{to_dev(jp.strip())}”, '
                    f'not anusvāra', gv[k1][2], gv[k2][2], toks, sub, edit)
        # --- the upasarga आ before a consonant-initial word stands apart: it merges with the word
        # before it or not at all, never with a ल॑भेत after it (श्वे॒तमा ल॑भेत, ए॒वाऽऽ ल॑भेत; user, 2026-12-08)
        if (strip(a[3]) == 'A' and (i == 0 or pv[i - 1][2] != a[2]) and hc and k1 is not None):
            p = gv[k1][2] + 1
            while p < len(gslp) and gslp[p] in MARKS + "'":
                p += 1
            if gslp[p:p + 1].strip() and gslp[p:p + 1] not in '।॥':
                add('avagraha', f'the upasarga आ joined to {to_dev(b[3])}: it stands apart before a consonant',
                    gv[k1][2], p + 1, toks, 'upasarga आ joined to the next word', (p, 0, ' '))
        # --- avagraha: a word-initial अ/आ lost in sandhi
        if b[0] in 'aA' and not hc and (k1 is None) != (k2 is None):
            k = k1 if k1 is not None else k2
            gvow = gv[k][0]
            if gvow in 'eo' and b[0] == 'a':
                how = 'after ए/ओ'                         # ते᳚ऽब्रुवन्, देवोऽसि
            elif gvow == 'A' and a[0] in 'aA':
                how = 'merged into आ'                     # माऽघशꣳ॑सो (अ/आ + अ), नाऽऽर्ति॑म् (अ/आ + आ)
            else:
                continue                                  # यण् etc.: the initial vowel survives
            # the first word must end in its vowel (a visarga only where अः became ओ): तस्मा॑त् + अश्वः॑ is
            # तस्मा॒दश्वः॑ and अ॒प॒स्याः॑ + उप॑ is अप॒स्या॑ उप॑, no vowel lost
            tail = re.search('[^' + VOW + ']*$', strip(a[3])).group(0)
            if tail and not (tail == 'H' and how == 'after ए/ओ'):
                continue
            if k in merged_k:
                continue      # the same merged vowel as the junction before (इह + आ + असदः): one card, ऽऽऽ
            merged_k.add(k)
            nxt = gv[k + 1][2] if k + 1 < len(gv) else len(gslp)
            j = gslp[gv[k][2] + 1:nxt]
            m = re.search(AV, j)
            n = m.group(0).count("'") if m else 0
            L = len(m.group(0)) if m else 0
            want = 1 if b[0] == 'a' else 2
            # the upasarga आ: show the next pada too; when that one's अ is lost as well, three words
            # have merged and the saṃhitā writes ऽऽऽ (योनि॑मि॒हाऽऽऽस॑दः = इह + आ + असदः)
            c = next((x for x in pv[i + 2:i + 3] if x[2] != b[2]), None)
            more = ()
            if strip(b[3]) == 'A' and c is not None:
                if c[6] not in toks:
                    more = (c[6],)
                if c[0] == 'a' and g_of.get(i + 2) is None and not head_cons(c[3]):
                    want = 3
            # an avagraha between anudāttas carries ॒: the written vowels on both sides are anudātta
            # (राष्ट्रे॒ऽ॒स्मि॒न्, सो॒ऽ॒स्मि॒ताम्); otherwise it is bare (हा॒ऽऽत्मान॑म्, नाके॒ऽग्निः)
            anu = '_' in gv[k][3] and k + 1 < len(gv) and '_' in gv[k + 1][3]
            mk = '_' if anu else ''
            if m:
                for p in range(gv[k][2] + 1 + m.start(), gv[k][2] + 1 + m.end()):
                    explained.add(p)
            # the rule as practised: ऽ after ए/ओ and after आ; ऽऽ for a lost आ; a short अ + अ is not marked
            first = 'ए/ओ' if how == 'after ए/ओ' else ('अ' if a[0] == 'a' else 'आ')
            STATS[(f'{first} + {to_dev(b[0])}', n)] += 1
            exp = 'ऽ' * want
            if first == 'अ' and want == 1:
                if n:
                    add('avagraha', f'pada {to_dev(a[3])} + {to_dev(b[3])} & short अ + अ, which is usually left '
                        f'unmarked (ध॒र्मा॑ऽसि against प्रार्प॑यतु), has {"ऽ" * n}', gv[k][2], nxt, toks,
                        'ऽ on short अ + अ', (gv[k][2] + 1 + m.start(), L, ''))
            elif n == 0 or (want == 1 and n not in (1, 3)) or (want == 2 and n < 2) or (want == 3 and n != 3):   # ऽऽऽ: three words merged (योनि॑मि॒हाऽऽऽस॑दः)
                if n:
                    sub = 'ऽ count'
                elif strip(a[3]) == 'A':
                    sub = 'missing after the upasarga आ'
                else:
                    sub = f'missing ({first} + {to_dev(b[0])})'
                edit = ((gv[k][2] + 1 + m.start(), L, ("'" + mk) * want) if n else
                        (after_marks(gv[k][2] + 1), 0, ("'" + mk) * want))
                if not n:
                    # only where the letters after the insertion are the rest of the pada word (आसी॒दास्त॑भ्नात्:
                    # the ऽऽ goes before स्त, not after the first आ)
                    rest = re.match('[^' + VOW + ']*', strip(b[3])[1:]).group(0)
                    there = re.match('[^' + VOW + ']*', strip(gslp[edit[0]:edit[0] + 12]).replace(' ', '')).group(0)
                    if rest:
                        # the first consonant is enough: यण् can grow the cluster (अभि + अमुम् -> भ्य)
                        ok = there[:1] == rest[:1]
                        if ok and gslp[edit[0]:edit[0] + 1] == ' ':
                            edit = (edit[0], 1, edit[2])    # the ऽ joins the words: वर्च॑साऽगथाः, not वर्च॑साऽ गथाः
                    else:
                        # the upasarga आ alone: ऽऽ before the space, as in इ॒हाऽऽ, पय॒साऽऽ (17× in TS 1–5);
                        # or, when the next word too begins with a lost अ, ऽऽऽ (योनि॑मि॒हाऽऽऽस॑दः = इह + आ + असदः)
                        ok = b[0] == 'A' and gslp[edit[0]:edit[0] + 1] == ' '
                        c = next((x for x in pv[i + 2:i + 3] if x[2] != b[2]), None)
                        if not ok and b[0] == 'A' and c is not None and c[0] == 'a' and g_of.get(i + 2) is None:
                            rest3 = re.match('[^' + VOW + ']*', strip(c[3])[1:]).group(0)
                            if rest3 and there[:1] == rest3[:1]:
                                ok, edit = True, (edit[0], 0, ("'" + mk) * 3)
                        if not ok and b[0] == "A" and c is not None and strip(c[3])[:1] not in VOW:
                            # the upasarga आ joined to its verb: ए॒वाऽऽल॑भेत
                            # only where the आ is fused to the word before (not a word-initial आ the pada misaligned)
                            ok = there[:1] == strip(c[3])[:1] and gv[k][2] > 0 and gslp[gv[k][2] - 1] not in ' \n'
                    if not ok:
                        edit = None
                add('avagraha', f'pada {to_dev(a[3])} + {to_dev(b[3])} & the initial {to_dev(b[0])} is lost; '
                    f'expected {exp}, the saṃhitā has {"none" if not n else "ऽ" * n}', gv[k][2], nxt, toks, sub, edit, more)
            elif n:
                has = '_' in m.group(0)
                if anu != has:
                    run = ("'" + mk) * n
                    add('avagraha', (f'pada {to_dev(a[3])} + {to_dev(b[3])} & the ऽ stands between anudāttas '
                                     f'(the syllables on both sides carry ॒), so it carries ॒') if anu else
                        (f'pada {to_dev(a[3])} + {to_dev(b[3])} & the syllables around the ऽ are not both anudātta, so it carries no svara'),
                        gv[k][2], nxt, toks, 'anudātta on ऽ' if anu else 'svara on ऽ to drop',
                        (gv[k][2] + 1 + m.start(), L, run))
    # every ऽ in the saṃhitā should be explained by a junction above
    for m in re.finditer(AV, gslp):
        if any(p in explained for p in range(m.start(), m.end())):
            continue
        k = sum(1 for v in gv if v[2] < m.start()) - 1
        i1 = src[k] if 0 <= k < len(src) else None
        i2 = src[k + 1] if k + 1 < len(src) else None
        toks = []
        for i in sorted({i for i in (i1 - 1 if i1 else None, i1, i2) if i is not None}):
            if pv[i][6] not in toks:
                toks.append(pv[i][6])
        n = m.group(0).count("'")
        if gslp[m.start() - 1:m.start()] == ')' and gslp[m.end():m.end() + 1] == 'H':
            # kept on purpose: का॒र्या(३)ऽः. A visarga straight after the pluta mark (३) has no letter
            # to sit on and renders with a dotted circle; the ऽ carries it. Nothing is elided.
            continue
        # the alignment can miss a lost अ/आ (स्वाहा॒ऽग्नये॑, ओजो॑ऽसि): explained if a pada word nearby
        # starts with अ/आ and goes on with the letter that follows the ऽ
        nxt_ch = strip(gslp[m.end():m.end() + 3]).lstrip()[:1]
        near = [x for x in (i1, i2) if x is not None]
        if n == 2 and any(strip(pv[x][3]) == 'A' for x in near):
            continue      # the upasarga आ before a consonant: ऽऽ as practised (प्रत्याऽऽत॑नुष्व, तदाऽऽशा᳚स्ते)
        if near and nxt_ch:
            wn = {pv[x][2] for x in range(max(0, min(near) - 6), min(len(pv), max(near) + 7))}
            heads = {strip(pv[x][3]) for x in range(len(pv)) if pv[x][2] in wn}
            # members of an analysed compound too (पु॒रो॒नु॒वा॒क्या॑या॒मिति॑ पुरः-अ॒नु॒वा॒क्या॑याम्)
            heads |= {strip(to_slp(part)) for x in range(len(pv)) if pv[x][2] in wn
                      for part in re.split(r'[-\s]', pv[x][6]) if part}
            if any(h[:1] in ('a', 'A') and h[1:2] == nxt_ch for h in heads):
                continue
        if (i1 is None or i2 is None) and 0 <= k < len(gv) and gv[k][0] in 'eoA':
            continue     # no pada words here (the pada abbreviates उ॒प॒या॒मगृ॑हीतोऽसि…): an ordinary ऽ after ए/ओ/आ
        if i1 is None or i2 is None:
            sub, why = 'pada does not align here', 'ऽ at a place where the pada words do not line up with the saṃhitā'
        elif n >= 2 and pv[i1][0] == 'A' and (i1 == 0 or pv[i1 - 1][2] != pv[i1][2]):
            sub, why = 'ऽऽ after an आ that is not lost', \
                f'ऽऽ after the initial आ of {to_dev(pv[i1][3])}, which stays (यण् or a consonant before it); nothing is elided'
        else:
            sub, why = 'ऽ with nothing lost', 'ऽ where the pada shows no lost अ/आ at a word junction'
        if sub == 'pada does not align here':
            edit = None
        elif (sub == 'ऽ with nothing lost' and pv[i1][2] != pv[i2][2]
              and strip(pv[i2][3])[:1] == strip(gslp[m.end():m.end() + 2])[:1]):
            edit = (m.start(), len(m.group(0)), ' ')         # the words split here: ऽ becomes a space (मर्तो॑ऽवृणीत -> मर्तो॑ वृणीत)
        else:
            edit = (m.start(), len(m.group(0)), '')          # inside a word: a spurious ऽ just goes (अ॑नभिशस्ते॒ऽन्यमनु॑)
        add('avagraha', why, m.start(), m.end(), toks, sub, edit)
    return out


def main():
    pada, _, _ = T.load_pada()
    gold = T.load_gold()
    upto = tuple(map(int, os.environ.get('UPTO', '8').split('.')))
    anus = OrderedDict()
    for pid in pada:
        if tuple(map(int, pid.split('.')))[:len(upto)] < upto:
            anus.setdefault(pid.rsplit('.', 1)[0], []).append(pid)
    refs = T.prashna_refs(pada)
    items = []
    for pids in anus.values():
        items += check(pids, pada, gold, refs)
    for it in items:
        it['id'] = f"{it['kind']}-{it['pid']}-" + hashlib.sha1((it['gold'] + '|' + it.pop('id_pada') + '|' + it['sub']).encode()).hexdigest()[:10]   # the third pada shown for the upasarga आ is not hashed: ids stay as they were
    seen = Counter()
    for it in items:                       # the same word twice in a panchāśat: number the repeats
        seen[it['id']] += 1
        if seen[it['id']] > 1:
            it['id'] += f"-{seen[it['id']]}"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        stats = [[k[0], k[1], v] for k, v in sorted(STATS.items())]
        json.dump(dict(generated=time.strftime('%Y-%m-%d %H:%M'), stats=stats, items=items), fh, ensure_ascii=False, indent=0)
    print(len(items), Counter((i['kind'], i['sub']) for i in items))
    return items


if __name__ == '__main__':
    main()
