"""Parse one pada-pAtha token into its saMhitA-relevant head word.

Token shapes (accents omitted):
  plain           देवः
  upasarga+iti    प्रेति  (= प्र)          -> kind 'upasarga'
  pragrhya        विष्णो इति              -> kind 'pragrhya'
  compound        उपायव इत्युप-आयवः       -> kind 'compound', parts ['उप','आयवः']
                  अष्टाकपालमित्यष्टा-कपालम्
  pragrhya cpd    इन्द्रवायू इतीन्द्र-वायू  -> kind 'compound', pragrhya=True

head is returned with the accents it carries in the token.
"""
import difflib
import re

ACC = '॒॑᳚'
ACC_RE = re.compile('[' + ACC + ']')
VIRAMA = '्'
VSIGNS = 'ािीुूृॄॢेैोौ'

# upasarga / particle + iti, as written in this pada text  ->  head
UPASARGA_ITI = {
    'एति': 'आ', 'प्रेति': 'प्र', 'उपेति': 'उप', 'समिति': 'सम्', 'अवेति': 'अव',
    'वीति': 'वि', 'अन्विति': 'अनु', 'प्रतीति': 'प्रति', 'निरिति': 'निः',
    'अभीति': 'अभि', 'उदिति': 'उत्', 'परीति': 'परि', 'अपेति': 'अप', 'नीति': 'नि',
    'अधीति': 'अधि', 'अपीति': 'अपि', 'परेति': 'परा', 'अतीति': 'अति', 'स्विति': 'सु',
    'दुरिति': 'दुः', 'अवीति': 'अवि', 'आविरिति': 'आविः', 'तिर इति': 'तिरः',
    'पुर इति': 'पुरः', 'अन्तरिति': 'अन्तः', 'प्रादुरिति': 'प्रादुः', 'बहिरिति': 'बहिः',
}

INDEP = {'ा': 'आ', 'ि': 'इ', 'ी': 'ई', 'ु': 'उ', 'ू': 'ऊ', 'ृ': 'ऋ', 'े': 'ए', 'ै': 'ऐ', 'ो': 'ओ', 'ौ': 'औ'}


def strip_acc(s):
    return ACC_RE.sub('', s)


def split_trailing_acc(s):
    m = re.search('[' + ACC + ']*$', s)
    return s[:m.start()], s[m.start():]


def final_unit(word):
    """Final 'sound' of an accentless word: 'ः', 'C्' consonant, a vowel sign, or 'अ' (inherent a)."""
    w = strip_acc(word)
    if w.endswith('ः'):
        return 'ः'
    if w.endswith(VIRAMA):
        return w[-2:]
    if w.endswith('ꣳ') or w.endswith('ꣴ') or w.endswith('ं'):
        return 'ं'
    if w and w[-1] in VSIGNS:
        return w[-1]
    if w and w[-1] in INDEP.values() or (w and w[-1] in 'अइउऋ'):
        return w[-1]
    return 'अ'


VOICED = {'द': 'त्', 'ग': 'क्', 'ड': 'ट्', 'ब': 'प्'}


def tail_sub(body, plain, repl):
    """If body ends with `plain` (accents may be interleaved), replace it by repl and move the
    accents found inside the match to the end. Returns new string or None."""
    if not plain:
        b, acc = split_trailing_acc(body)
        return b + repl + acc
    pat = ''.join(re.escape(c) + '[' + ACC + ']*' for c in plain) + '$'
    m = re.search(pat, body)
    if not m:
        return None
    acc = ''.join(c for c in m.group(0) if c in ACC)
    pre = body[:m.start()]
    if repl[:1] and '\u093e' <= repl[0] <= '\u094c':       # vowel sign: goes before accents
        p2, pacc = split_trailing_acc(pre)
        return p2 + repl + pacc + acc
    return pre + repl + acc


def restore_head(fused, split_final):
    """fused: head with its iti-sandhi ending (accents kept), cut before the iti core
    ('ति'/'त्य'/'ती'). split_final: final_unit of the analysed (hyphenated) form."""
    body = fused
    spaced = re.search(r' इ?$', body) is not None
    if spaced:
        body = re.sub(r' इ?$', '', body)
        if split_final == 'ः':
            return tail_sub(body, '', 'ः')
        if split_final in ('े',) and not strip_acc(body).endswith('े'):
            return tail_sub(body, '', 'े')          # e + iti -> a iti
        if split_final == 'ै':
            r = tail_sub(body, 'ा', 'ै')            # ai + iti -> A iti
            if r is not None:
                return r
        return body
    if split_final == 'ः':
        for p in ('रि', 'र'):
            r = tail_sub(body, p, 'ः')
            if r is not None:
                return r
        return body
    if split_final.endswith(VIRAMA) or split_final == 'ं':
        b = tail_sub(body, 'ि', '') or body
        b, acc = split_trailing_acc(b)
        last = b[-1:]
        if split_final == 'ं':
            return b[:-1] + 'म्' + acc
        cons = split_final[0]
        if last != cons and last in VOICED and VOICED[last][0] == cons:
            last = cons
        return b[:-1] + last + VIRAMA + acc
    tgt = '' if split_final == 'अ' else split_final
    for plain, repl in (('्वि', tgt), ('ावि', 'ौ'), ('ायि', 'ै'), ('वि', 'ो'),
                        ('े', tgt), ('ी', tgt), ('ि', tgt), ('ू', tgt)):
        if plain == 'ावि' and split_final != 'ौ': continue
        if plain == 'ायि' and split_final != 'ै': continue
        if plain == '्वि' and split_final not in ('ु', 'ू'): continue
        if plain == 'वि' and split_final != 'ो': continue
        r = tail_sub(body, plain, repl)
        if r is not None:
            return r
    return body


ITI_CORE = re.compile(r'(ति[' + ACC + r']*(?: |$)|त्य|ती)')


def _letters(s):
    return re.sub(r'[^ऀ-ॿ꣰-ꣿ]|[' + ACC + r'\-ऽ]', '', s)


def _split_start(after, core):
    """Return analysed form S given text after the iti core."""
    if core.startswith('ति'):
        return after.lstrip()
    if core == 'ती':                     # iti + i/I
        return 'इ' + after
    # 'त्य' + vowel sign or nothing (= a)
    if after and after[0] in INDEP:
        return INDEP[after[0]] + after[1:]
    return 'अ' + after


def _all_anudatta(t):
    """ए॒ति॒ (the verb, unaccented) is not एति॑ (the upasarga आ with इति): an upasarga's pada
    form always has an udātta or svarita, so a token with ॒ on every syllable is a plain word."""
    import accent as AC
    from translit import to_slp
    vm = AC.vowels_marks(to_slp(t))
    return bool(vm) and all('_' in m for _, m, _, _ in vm)


def parse_token(tok):
    t = tok.strip()
    plain = strip_acc(t)
    if '-' not in t:
        if plain in UPASARGA_ITI and not _all_anudatta(t):
            head = UPASARGA_ITI[plain]
            # keep accent pattern: upasarga head gets accent of its first syllable in token
            acc = ''
            m = re.match(r'[^' + ACC + r']+?([' + ACC + r']+)', t)
            return {'kind': 'upasarga', 'head': head, 'tok': t}
        m = re.match(r'^(.*\S)[ ]इ(ति[' + ACC + r']*)$', t)
        if m:
            return {'kind': 'pragrhya', 'head': m.group(1), 'tok': t}
        return {'kind': 'plain', 'head': t, 'tok': t}
    # compound: choose the iti occurrence whose head best matches the analysis
    best = None
    for m in ITI_CORE.finditer(t):
        fused, core, after = t[:m.start()], m.group(1), t[m.end():]
        if '-' in fused or '-' not in after:
            continue
        if not core.startswith('ति') and ' ' in after.split('-')[0]:
            continue
        S = _split_start(after, core.strip(ACC + ' '))
        head = restore_head(fused, final_unit(S))
        score = difflib.SequenceMatcher(None, _letters(head), _letters(S)).ratio()
        if best is None or score > best[0]:
            best = (score, head, S)
    if best is None:
        return {'kind': 'unparsed', 'head': t, 'tok': t}
    score, head, S = best
    sp = re.match(r'^(.*?) इ', t)
    pragrhya = bool(sp and re.search(r'[ीूेो][' + ACC + r']*$', sp.group(1)))
    return {'kind': 'compound', 'head': head, 'parts': S.split('-'), 'tok': t,
            'score': round(score, 2), 'pragrhya': pragrhya}


if __name__ == '__main__':
    import sys
    for a in sys.argv[1:]:
        print(parse_token(a))
