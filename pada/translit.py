"""Devanagari <-> SLP1 (extended) for Taittiriya texts.

Extensions to SLP1:
  ꣳ '#'   ꣴ '$'   ँ '!'   virama before an independent vowel (र्ऋ) '+'   ऽ "'"   ॑ '^'  ॒ '_'  ᳚ '"'   ळ 'L'
Any other character (digits, parens, spaces, dandas, '-') passes through unchanged.
Round trip dev -> slp -> dev is exact for well-formed text (tested in __main__).
"""

VOWELS = {'अ': 'a', 'आ': 'A', 'इ': 'i', 'ई': 'I', 'उ': 'u', 'ऊ': 'U', 'ऋ': 'f', 'ॠ': 'F',
          'ऌ': 'x', 'ए': 'e', 'ऐ': 'E', 'ओ': 'o', 'औ': 'O'}
MATRAS = {'ा': 'A', 'ि': 'i', 'ी': 'I', 'ु': 'u', 'ू': 'U', 'ृ': 'f', 'ॄ': 'F', 'ॢ': 'x',
          'े': 'e', 'ै': 'E', 'ो': 'o', 'ौ': 'O'}
CONS = {'क': 'k', 'ख': 'K', 'ग': 'g', 'घ': 'G', 'ङ': 'N', 'च': 'c', 'छ': 'C', 'ज': 'j',
        'झ': 'J', 'ञ': 'Y', 'ट': 'w', 'ठ': 'W', 'ड': 'q', 'ढ': 'Q', 'ण': 'R', 'त': 't',
        'थ': 'T', 'द': 'd', 'ध': 'D', 'न': 'n', 'प': 'p', 'फ': 'P', 'ब': 'b', 'भ': 'B',
        'म': 'm', 'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'श': 'S', 'ष': 'z', 'स': 's',
        'ह': 'h', 'ळ': 'L'}
MARKS = {'ं': 'M', 'ः': 'H', 'ꣳ': '#', 'ꣴ': '$', 'ँ': '!', 'ऽ': "'", '॑': '^',
         '॒': '_', '᳚': '"'}
VIRAMA = '्'

R_VOWELS = {v: k for k, v in VOWELS.items()}
R_MATRAS = {v: k for k, v in MATRAS.items()}
R_CONS = {v: k for k, v in CONS.items()}
R_MARKS = {v: k for k, v in MARKS.items()}

SLP_VOWELS = set('aAiIuUfFxeEoO')
SLP_CONS = set(CONS.values())


def to_slp(s):
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in CONS:
            out.append(CONS[c])
            j = i + 1
            # accents may not sit between consonant and matra/virama in valid text
            if j < n and s[j] == VIRAMA:
                if j + 1 < n and s[j + 1] in VOWELS:
                    out.append('+')
                i = j + 1
                continue
            if j < n and s[j] in MATRAS:
                out.append(MATRAS[s[j]])
                i = j + 1
                continue
            out.append('a')
            i = j
            continue
        if c in VOWELS:
            out.append(VOWELS[c])
        elif c in MARKS:
            out.append(MARKS[c])
        elif c == VIRAMA:
            out.append('')          # stray virama
        else:
            out.append(c)
        i += 1
    return ''.join(out)


def to_dev(s):
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in SLP_CONS:
            out.append(R_CONS[c])
            j = i + 1
            if j < n and s[j] == '+':
                out.append(VIRAMA)
                i = j + 1
                continue
            if j < n and s[j] in SLP_VOWELS:
                if s[j] != 'a':
                    out.append(R_MATRAS[s[j]])
                i = j + 1
            else:
                out.append(VIRAMA)
                i = j
            continue
        if c in SLP_VOWELS:
            out.append(R_VOWELS[c])
        elif c in R_MARKS:
            out.append(R_MARKS[c])
        else:
            out.append(c)
        i += 1
    return ''.join(out)


if __name__ == '__main__':
    import json, os, sys
    sys.path.insert(0, os.path.dirname(__file__))
    import tsdata as T
    bad = 0
    for r in T.load_gold().values():
        if to_dev(to_slp(r['text'])) != r['text']:
            bad += 1
            if bad < 5:
                a, b = r['text'], to_dev(to_slp(r['text']))
                k = next(i for i in range(min(len(a), len(b))) if a[i] != b[i])
                print(r['id'], repr(a[k-5:k+10]), repr(b[k-5:k+10]))
    print('gold round-trip failures:', bad)
    print(to_slp('इ॒षे त्वो॒र्जे त्वा॑ वा॒यवः॑ स्थोपा॒यवः॑'))
