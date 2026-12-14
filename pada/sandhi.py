"""Pada -> samhita: external sandhi on SLP1 strings (accents stripped for Phase 1).

Every rule has an id; join() returns the id that fired so validate.py can count them.
Words are SLP1, accentless. Pluta words carry '(३)'.
"""
import re

VOW = 'aAiIuUfFxeEoO'
SHORT = 'aiufx'
CONS = set('kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL')
VOICED_CONS = set('gGNjJYqQRdDnbBmyrlvhL')
NASAL_OF = {'k': 'N', 'c': 'Y', 'w': 'R', 't': 'n', 'p': 'm'}
VOICE = {'k': 'g', 'c': 'j', 'w': 'q', 't': 'd', 'p': 'b'}
DEVOICE = {'g': 'k', 'j': 'c', 'q': 'w', 'd': 't', 'b': 'p'}
ASP = {'g': 'G', 'j': 'J', 'q': 'Q', 'd': 'D', 'b': 'B'}
SAVARNA = {'a': 'A', 'A': 'A', 'i': 'I', 'I': 'I', 'u': 'U', 'U': 'U', 'f': 'F', 'F': 'F'}
YAN = {'i': 'y', 'I': 'y', 'u': 'v', 'U': 'v', 'f': 'r', 'F': 'r', 'x': 'l'}

PLUTA = '(३)'

# words whose visarga is an underlying r (take r before vowels / voiced, even after a/A)
R_STEMS = {'punaH', 'antaH', 'prAtaH', 'ahaH', 'suvaH', 'akaH'}
SA_WORDS = {'saH', 'ezaH', 'syaH'}


def is_vowel(c):
    return c in VOW


def conjunct_follows(R):
    """True if R starts with two consonants (a conjunct)."""
    return len(R) > 1 and R[0] in CONS and R[1] in CONS


def nasal_gm(R, pre):
    return '$' if conjunct_follows(R) else '#'


def vowel_sandhi(L, R):
    lf, rf = L[-1], R[0]
    if lf in 'aA':
        if rf in 'aA':
            if len(R) == 1:
                return L[:-1] + 'A', '', '', 'V-savarna-lone'   # नाम्ना + आ + इहि -> नाम्नेहि
            if lf == 'A' and rf == 'a':
                return L, "'" + R[1:], '', 'V-A+a-avagraha'      # TS: मा ऽघशꣳसः
            if rf == 'A':
                return L[:-1] + 'A', "''" + R[1:], '', 'V-a/A+A-avagraha'
            return L[:-1] + 'A' + R[1:], '', '', 'V-savarna-a'
        if rf in 'iI':
            return L[:-1] + 'e' + R[1:], '', '', 'V-guna-i'
        if rf in 'uU':
            return L[:-1] + 'o' + R[1:], '', '', 'V-guna-u'
        if rf in 'fF':
            return L[:-1] + 'ar' + R[1:], '', '', 'V-guna-f'   # (upasarga: see join)
        if rf in 'eE':
            return L[:-1] + 'E' + R[1:], '', '', 'V-vrddhi-e'
        if rf in 'oO':
            return L[:-1] + 'O' + R[1:], '', '', 'V-vrddhi-o'
    if lf in 'iIuUfF':
        if SAVARNA.get(lf) == SAVARNA.get(rf):
            return L[:-1] + SAVARNA[lf] + R[1:], '', '', 'V-savarna'
        return L[:-1] + YAN[lf] + R, '', '', 'V-yan'
    if lf in 'eo':
        if rf == 'a':
            return L, "'" + R[1:], '', 'V-eo+a-purvarupa'
        if lf == 'o':
            return L[:-1] + 'av' + R, '', '', 'V-o-av'          # कृशानवेते, विष्णवुत (vocatives)
        return L[:-1] + 'a', R, ' ', 'V-eo-elide'
    if lf == 'E':
        return L[:-1] + 'A', R, ' ', 'V-E-elide'
    if lf == 'O':
        return L[:-1] + 'Av' + R, '', '', 'V-O-av'
    return L, R, ' ', 'V-none'


def visarga_sandhi(L, R, lastw):
    pre = L[-2] if len(L) > 1 else ''
    rf = R[0]
    stem = L[:-1]
    if lastw in SA_WORDS and not is_vowel(rf):
        return stem, R, ' ', 'H-saH'
    if pre in 'aA' and lastw in R_STEMS and (is_vowel(rf) or rf in VOICED_CONS) \
            and not (lastw == 'suvaH' and rf == 'r'):
        if rf == 'r':
            return stem, R, ' ', 'H-r+r'
        return stem + 'r', R, '', 'H-rstem'
    if pre == 'a':
        if rf == 'a':
            return stem[:-1] + 'o', "'" + R[1:], '', 'H-aH+a'
        if is_vowel(rf):
            return stem, R, ' ', 'H-aH+V'
        if rf in VOICED_CONS:
            return stem[:-1] + 'o', R, ' ', 'H-aH+voiced'
    elif pre == 'A':
        if is_vowel(rf) or rf in VOICED_CONS:
            return stem, R, ' ', 'H-AH+voiced'
    elif pre in VOW:
        if is_vowel(rf):
            return stem + 'r', R, '', 'H-r+V'
        if rf == 'r':
            long_ = {'i': 'I', 'u': 'U'}.get(pre, pre)
            return stem[:-1] + long_, R, ' ', 'H-r+r'
        if rf in VOICED_CONS:
            return stem + 'r', R, '', 'H-r+voiced'
    if rf in 'cC':
        return stem + 'S', R, '', 'H-S'
    if rf in 'tT':
        return stem + 's', R, '', 'H-s'
    return L, R, ' ', 'H-keep'


def cons_sandhi(L, R):
    lf = L[-1]
    rf = R[0]
    stem = L[:-1]
    pre = L[-2] if len(L) > 1 else ''
    if lf == 'm':
        if is_vowel(rf):
            return L + R, '', '', 'C-m+V'
        if rf in 'rSzsh':
            return stem + nasal_gm(R, pre), R, ' ', 'C-m-gm'
        return stem + 'M', R, ' ', 'C-m-anusvara'
    if lf == 'n':
        if is_vowel(rf):
            if pre in SHORT:
                return L + 'n' + R, '', '', 'C-n-double'
            return L + R, '', '', 'C-n+V'
        if rf == 'c':
            return stem + '$S', R, '', 'C-n+c'
        if rf == 'C':
            return stem + 'Y', R, '', 'C-n+C'
        if rf in 'jJ':
            return stem + 'Y', R, '', 'C-n+j'
        if rf == 'S':
            return stem + 'Y' + 'C' + R[1:], '', '', 'C-n+S'
        if rf == 'l':
            return stem + '!l', R, '', 'C-n+l'
        if rf == 's':
            return stem + 'nT', R, '', 'C-n+s-ths'
        return L, R, '', 'C-n-join'
    if lf == 'N':
        if is_vowel(rf) and pre in SHORT:
            return L + 'N' + R, '', '', 'C-N-double'
        if rf == 's':
            return L + 'k', R, '', 'C-N+s'
        return L, R, '', 'C-N-join'
    if lf in VOICE or lf in DEVOICE:
        base = DEVOICE.get(lf, lf)
        if rf in 'nm':
            return stem + NASAL_OF[base], R, '', 'C-stop+nasal'
        if base == 't':
            if rf in 'cC':
                return stem + 'c', R, '', 'C-t+c'
            if rf in 'jJ':
                return stem + 'j', R, '', 'C-t+j'
            if rf == 'S':
                return stem + 'c' + 'C' + R[1:], '', '', 'C-t+S'
            if rf == 'l':
                return stem + 'l', R, '', 'C-t+l'
            if rf == 's':
                return stem + 'T', R, '', 'C-t+s-ths'
        if base in 'kw' and rf == 'S':
            return stem + base, 'C' + R[1:], '', 'C-k/w+S-ch'
        if base == 'w' and rf == 's':
            return L + 'T', R, '', 'C-w+s-ths'
        if base == 'k' and rf == 's':
            return stem + 'K', R, '', 'C-k+s-kh'
        if base == 'p' and rf == 's':
            return stem + 'P', R, '', 'C-p+s-ph'
        if rf == 'h':
            v = VOICE[base]
            return stem + v + ASP[v] + R[1:], '', '', 'C-stop+h'
        if is_vowel(rf) or rf in VOICED_CONS:
            return stem + VOICE[base], R, '', 'C-voice'
        return stem + base, R, '', 'C-unvoiced'
    return L, R, '', 'C-join'


UPASARGA_R = ('pra', 'parA', 'pari', 'nir', 'niH', 'antar', 'antaH')
SATVA_UPA = ('prati', 'ni', 'vi', 'aBi', 'anu', 'pari', 'aDi', 'su', 'nir', 'niH')
SATVA_DEFAULT = ('prati', 'ni', 'vi', 'pari', 'aDi', 'su', 'nir', 'niH')


def join(L, R, pragrhya=False, lastw='', upasarga=False):
    """Sandhi between accumulated left word L and next word R.
    Returns (left_out, right_out, sep, rule). r == '' and sep == '' means fully merged."""
    if L.endswith('nn') and L[-3:-2] in SHORT:
        L = L[:-1]                       # pada/pause form न्न् -> न् before a following word
    if L.endswith('NN'):
        L = L[:-1]
    if upasarga and R[:1] == 'n' and any(lastw == u for u in UPASARGA_R):
        R = 'R' + R[1:]                  # natva: pra + nayati -> praRayati
    if upasarga and R[:1] == 's' and lastw in SATVA_DEFAULT and len(R) > 1 and R[1] in 'tTaAiIuUeEoOvY':
        R = 'z' + R[1:]
        if R[1:2] in 'tT':
            R = 'z' + {'t': 'w', 'T': 'W'}[R[1]] + R[2:]
        return L + R, '', '', 'satva-upasarga'
    if R[:1] == 'C' and L[-1:] in VOW and upasarga:
        R = 'c' + R                      # TS: upasarga vowel + छ -> च्छ
    if upasarga and L[-1:] in 'aA' and R[:1] == 'f':
        return L[:-1] + 'Ar' + R[1:], '', '', 'V-upasarga+f-vrddhi'   # आ+ऋच्छति -> आर्च्छति
    if re.search(r'\(३\)H$', L):
        if is_vowel(R[0]):
            return L[:-1], R, ' ', 'pluta-H'
        if R[0] in VOICED_CONS and L[-5:-4] not in ('a', 'A'):
            return L[:-1] + 'r', R, '', 'pluta-H-r'         # अग्नी(३)र्नोपस्थे
        return L, R, ' ', 'pluta-H-keep'                    # पत्नीवा(३)ः सजूः
    if lastw == 'u' and R.startswith('su') and L.endswith('u'):
        return L[:-1] + 'U', 'zu' + R[2:], ' ', 'U-zu'           # ऊ॒ षु
    if lastw in ('su', 'uru') and R == 'naH':
        R = 'RaH'                                               # षु णः, उरु णः
    if lastw in ('tu', 'nu') and R in ('vE', 'vA'):
        return L[:-1] + R, '', '', 'tu-vai'
    lf = L[-1]
    if L.endswith(PLUTA):
        return L, R, ' ', 'pluta'
    if is_vowel(lf):
        if is_vowel(R[0]):
            if pragrhya:
                return L, R, ' ', 'V-pragrhya'
            return vowel_sandhi(L, R)
        return L, R, ' ', 'V+C'
    if lf == 'H':
        return visarga_sandhi(L, R, lastw)
    if lf in 'M#$!':
        return L, R, ' ', 'anusvara'
    return cons_sandhi(L, R)


def pada_head_slp(w):
    """Normalise pada-only spellings of a head word (SLP, accentless)."""
    # pada doubles y/v/l after anusvara: सव्वँथ्सर -> संवथ्सर, शय्योँः -> शंयोः
    w = re.sub(r'([yvl])\1([aAiIuUfeEoO])!', r'M\1\2', w)
    w = w.replace('ndD', 'nD').replace('ttr', 'tr')
    w = re.sub(r'k(?=s)', 'K', w)                           # ऋक्साम -> ऋख्साम (TS writes ख्स)
    return w


def alternatives(L, R, prim, lastw, vb=False):
    """Extra candidate outcomes at junctions where the TS choice is lexical/conditional.
    prim = (l, r, sep, rule) from join(). Returned alternatives get logged when chosen."""
    l, r, sep, rule = prim
    alts = []
    if rule == 'satva-upasarga':
        a = join(L, R, False, lastw, False)
        return [(a[0], a[1], a[2], 'no-satva')]
    out = l + sep + r
    # sandhi-less junction (unmarked pause in prose, mostly at vakya boundaries)
    if vb and rule not in ('V+C', 'anusvara', 'pluta'):
        alts.append((L, R, ' ', 'vakya-pause'))
    # satva of a following s after i/u/e/o/r/k (नि॒ष्टपामि, ऊ॒ षु, विष्यामि, माकि॑ष्टे)
    if R[:1] == 's' and len(R) > 1 and (L[-1:] in 'iIuUfeEoOkr' or rule == 'H-s'):
        R2 = 'z' + {'t': 'w', 'T': 'W'}.get(R[1], R[1]) + R[2:]
        if rule == 'H-s':
            alts.append((l[:-1] + 'z', 'w' + R[1:] if R[0] == 't' else R, '', 'satva-H'))
        else:
            alts.append((L + R2, '', '', 'satva-ext') if sep == '' else (L, R2, sep or ' ', 'satva-ext'))
    if rule == 'H-s':
        if R[:1] == 't':
            alts.append((l[:-1] + 'z', 'w' + R[1:], '', 'satva-H-t'))
        alts.append((L, R, ' ', 'H-s-keepH'))
    # ṇatva after r/ṛ in left word (pra + anudanta -> prARudanta, uru + naH -> uruRaH)
    m = re.search(r'n', out[len(L) - 1:len(L) + 3])
    if m and re.search(r'[rfF]', L) :
        k = len(L) - 1 + m.start()
        alts.append((out[:k] + 'R' + out[k + 1:], '', '', 'natva-ext'))
    # m before consonant written as nasal consonant (विषन्नः, सम्मिमिक्षिरे, हव्यम्वर्धन्तु)
    if rule in ('C-m-anusvara', 'C-m-gm'):
        alts.append((L[:-1] + ('n' if R[:1] == 'n' else 'm') + R, '', '', 'C-m-joined'))
    if rule in ('V-A+a-avagraha', 'V-a/A+A-avagraha'):
        alts.append((L[:-1] + 'A' + R[1:], '', '', 'V-A+a-merge'))
        alts.append((L, R, ' ', 'V-A+a-keep'))
    if rule == 'V-guna-f':
        alts.append((L[:-1] + 'Ar' + R[1:], '', '', 'V-f-vrddhi'))
    if rule == 'C-n+V' and L[-2:-1] in 'AIU':
        alts.append((L[:-1] + '#r' + R, '', '', 'C-long+n+V-gmr'))
    if lastw in SATVA_UPA and lastw not in SATVA_DEFAULT and R[:1] == 's' and len(R) > 1:
        R2 = 'z' + ({'t': 'w', 'T': 'W'}.get(R[1], R[1])) + R[2:]
        alts.append((L + R2, '', '', 'satva-alt'))
    if lastw == 'saH' and rule == 'H-aH+V':
        a = vowel_sandhi('sa', R)
        alts.append((L[:-3] + a[0], a[1], a[2], 'H-saH+V-merge'))     # स इत् -> सेत्
    if rule == 'V-eo+a-purvarupa':
        alts.append((L, R, ' ', 'V-eo+a-keep'))
    elif rule == 'H-aH+a':
        alts.append((L[:-2] + 'o', R, ' ', 'H-aH+a-keep'))
    elif rule == 'C-n+c':
        alts.append((L[:-1] + 'Y', R, '', 'C-n+c-Yc'))
    elif rule == 'C-n-join' and R[:1] in 'tT':
        alts.append((L[:-1] + '$s', R, '', 'C-n+t-Ms'))
    elif rule == 'V-o-av':
        alts.append((L[:-1] + 'a', R, ' ', 'V-eo-elide'))
    elif rule == 'C-n+V' and L[-2:-1] in 'AIU':
        alts.append((L[:-1] + '#', R, ' ', 'C-long+n+V-gm'))
    elif rule == 'H-keep' and R[:1] in 'pPkK':
        pre = L[-2:-1]
        alts.append((L[:-1] + ('z' if pre in 'iIuUeEoO' else 's'), R, '', 'H-s-before-pk'))
    elif rule in ('H-aH+V', 'H-aH+voiced', 'H-AH+voiced', 'H-aH+a') and lastw not in R_STEMS:
        alts.append((L[:-1] + 'r', R, '', 'H-rstem-alt'))
    if rule in ('V+C', 'V-pragrhya') and L[-1:] in 'aiu' and not L.endswith(PLUTA):
        alts.append((L[:-1] + {'a': 'A', 'i': 'I', 'u': 'U'}[L[-1]], R, sep or ' ', 'V-samhita-dirgha'))
    return alts


PAUSE_PIDS = set()   # panchashats whose preceding panchashat ends in a pause (see pause_pids)


def pause_pids(pids, items_by_pid, gold_last, gold_first=None):
    """The panchashats (of one anuvāka) before which the saṃhitā pauses: the previous panchashat
    ends, without a hyphen, on the pausal form of its last pada word, and this one starts with its
    first pada word untouched (not अ॒र्वाङ् | ख्सुव॒र्न). gold_last / gold_first: pid -> the
    panchashat's last / first gold word, plain SLP (last is None when hyphenated)."""
    out = set()
    for a, b in zip(pids, pids[1:]):
        g = gold_last.get(a)
        ws = [it for it in items_by_pid.get(a, []) if it[0] == 'w' and it[1]]
        nx = [it for it in items_by_pid.get(b, []) if it[0] == 'w' and it[1]]
        if not g or not ws:
            continue
        w = ws[-1][1]
        if not (g.endswith(w) or ((w.endswith('nn') or w.endswith('NN')) and g.endswith(w[:-1]))):
            continue
        if gold_first is not None and nx and gold_first.get(b) is not None:
            # only the opening letters: the word's own end may take sandhi with what follows
            f, h = gold_first[b].replace('#', 'M'), nx[0][1].replace('#', 'M')
            k = max(1, min(3, len(h) - 1))
            if f[:k] != h[:k]:
                continue
        out.add(b)
    return out


def generate(items, choices=None, log=None, start=0, srcmap=None):
    """items: sequence of ('w', slp, pragrhya, kind[, altword]) | ('pause',) | ('boundary', pid).
    choices: {choice_index: alt_index}. log: list to receive choice-point metadata.
    Returns ({pid: text}, rules). Text of a panchashat whose last word is fused with the
    next panchashat's first word ends in '-'."""
    choices = choices or {}
    segs = {}
    rules = []
    pid = None
    cur, cur_prag, lastw, last_upa = '', False, '', False
    pending = None
    cidx = 0
    vb = False

    src = []          # item indices merged into cur

    def emit(s, from_items=None):
        segs.setdefault(pid, []).append(s)
        if srcmap is not None:
            srcmap.setdefault(pid, []).append((s, list(from_items if from_items is not None else src)))

    for ii, it in enumerate(items, start):
        if it[0] == 'boundary':
            if not cur:
                pid = it[1]
            else:
                pending = it[1]
            continue
        if it[0] == 'vb':
            vb = True
            continue
        if it[0] == 'pause':
            if cur:
                emit(cur)
                emit('।', [])
            cur = ''
            continue
        w, prag = it[1], it[2]
        kind = it[3] if len(it) > 3 else 'plain'
        if len(it) > 4 and it[4]:
            alt = it[4]                      # (alt_word, alt_kind, label)
            k = choices.get(('w', ii), 0)
            if log is not None:
                log.append({'c': ('w', ii), 'pid': pending or pid, 'n': 2,
                            'rules': ['word-default', alt[2]], 'left': lastw, 'right': w})
            if k == 1:
                w, kind = alt[0], alt[1]
            cidx += 1
        if not w:
            continue
        if not cur:
            if pending:
                pid, pending = pending, None
            cur, cur_prag, lastw, last_upa = w, prag, w, kind == 'upasarga'
            src = [ii]
            continue
        if (cur.endswith('nn') and cur[-3:-2] in SHORT) or cur.endswith('NN'):
            cur = cur[:-1]                   # pada/pause form न्न् -> न् before a following word
        prim = join(cur, w, cur_prag, lastw, last_upa)
        alts = alternatives(cur, w, prim, lastw, vb)
        vb = False
        if pending and pending in PAUSE_PIDS:
            # the saṃhitā pauses at this panchashat end: the last word in its pausal (pada) form,
            # the next starting afresh (प्र॒जाप॑तेः | आप्त्यै॑, य॒ज्ञः | उपै॑ति)
            alts, prim = None, (cur, w, ' ', 'panchashat-pause')
        if alts:
            opts = [prim] + alts
            k = choices.get(('j', ii), 0)
            if k >= len(opts):
                k = 0
            if log is not None:
                log.append({'c': ('j', ii), 'pid': pending or pid, 'n': len(opts),
                            'rules': [o[3] for o in opts], 'left': lastw, 'right': w})
            l, r, sep, rule = opts[k]
            cidx += 1
        else:
            l, r, sep, rule = prim
        rules.append(rule)
        if pending:
            if r == '' and sep == '':
                pid, pending = pending, None     # merged word goes to the next panchashat
                cur, cur_prag, lastw, last_upa = l, prag, w, kind == 'upasarga'
                src.append(ii)
                continue
            emit(l + ('-' if sep == '' else ''), src + ([ii] if sep == '' else []))
            pid, pending = pending, None
            cur, cur_prag, lastw, last_upa = r, prag, w, kind == 'upasarga'
            src = [ii]
            continue
        if r == '' and sep == '':
            cur = l
            src.append(ii)
        elif sep == '':
            cur = l + ('+' if r[:1] in 'fF' and l[-1:] in CONS else '') + r
            src.append(ii)
        else:
            emit(l)
            cur = r
            src = [ii]
        cur_prag, lastw, last_upa = prag, w, kind == 'upasarga'
    if cur:
        emit(cur)
    return {k: ' '.join(v) for k, v in segs.items()}, rules
