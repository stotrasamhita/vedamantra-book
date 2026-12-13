"""Scan the saṃhitā (R0) for characters in places they cannot be (user, 2026-12-13).

Finds what the pada checks miss, e.g. text the pada does not cover (repeated passages)
or a mark that slipped beside a \\mbox{}:
  a svara or vowel sign with no letter before it (लो॒कयोर्॑\\mbox{}॑ध्नुवन्ति: ऋ lost),
  doubled or clashing svaras, a vowel sign after a vowel sign or a vowel,
  ँ anywhere but before ल्, a pluta, or before a doubled य्य/व्व (त्रील्लँ॒लामा॒ना for त्रीँल्ल॒लामा॒ना; तस्यैँ for तस्यै॒),
  Latin letters or ASCII digits inside Devanagari, a daṇḍa glued between letters,
  and any character outside the expected set.
Usage: python3 pada/char_scan.py [file ...]   (default: R0; prints only counts when all is clean)
       python3 pada/char_scan.py ashtakas/*.tex aranyakas/*.tex
"""
import os, re, sys, collections, unicodedata

R0 = os.path.join(os.path.dirname(__file__), '..', 'kandas', 'TaittiriyaSamhita-Kandas.R0.tex')
MATRA = 'ािीुूृॄॢेैोौ'
PATS = {
    'doubled svara': r'([॒॑᳚])\1',
    'clashing svaras': r'[॑᳚]॒|॒[॑᳚]|॑᳚|᳚॑',
    'vowel sign after a vowel sign or vowel': '[' + MATRA + 'ं][॒॑᳚]*[' + MATRA + ']|[अ-औ][॒॑᳚]*[' + MATRA + ']',
    'mark with no letter before it': r'(?:^|[\s{}\[\]~(-])[ािीुूृेैोौंः्॒॑᳚ँ]',
    'virāma then a vowel sign': '्[' + MATRA + 'ंः]',
    'anusvāra/visarga then a vowel sign': '[ंः][॒॑᳚]*[' + MATRA + '्]',
    'ँ not before ल् or a pluta': r'ँ(?![॒॑᳚]*(ल्|य्य|व्व|\(|-~\([०-९]+\)\s*ल्ल))',    # ँ in the anusvāra's place before a doubled य/व (ताञ्छँ॒य्य्व॑न्त॒), or at a pañcāśat end before ल्ल
    'Latin inside Devanagari': r'[ऀ-ॿ][A-Za-z]|[A-Za-z][ऀ-ॿ]',
    'ASCII digit inside Devanagari': r'[ऀ-ॿ][0-9]|[0-9][ऀ-ॿ]',
    'daṇḍa glued between letters': r'[क-ह][॒॑᳚]*।[क-ह]',
}
EXPECTED = set(chr(c) for c in range(0x0900, 0x0980)) | set('᳚ꣳꣴ‍‌–—’‘“”') | set(map(chr, range(32, 127))) | {'\n', '\t'}


def scan(path):
    raw = open(path, encoding='utf-8').read().replace('\r', '')
    text = re.sub(r'(?<!\\)%[^\n]*', lambda m: ' ' * len(m.group()), raw)      # comments out, positions kept
    text = re.sub(r'\\[A-Za-z]+', lambda m: ' ' * len(m.group()), text)      # TeX control words (\ip॥) too
    bad = 0
    for name, p in PATS.items():
        ms = list(re.finditer(p, text, re.M))
        bad += len(ms)
        if ms or path == R0:
            print('%s: %d' % (name, len(ms)))
        for m in ms[:20]:
            print('   %s:%d  %s' % (os.path.basename(path), text.count('\n', 0, m.start()) + 1,
                                   text[max(0, m.start() - 20):m.end() + 12].replace('\n', '¶')))
    odd = collections.Counter(c for c in text if c not in EXPECTED)
    for c, n in odd.most_common():
        bad += n
        where = [text.count('\n', 0, i) + 1 for i, x in enumerate(text) if x == c][:5]
        print('unexpected %s U+%04X %s: %d  (%s lines %s)' % (c, ord(c), unicodedata.name(c, '?'), n, os.path.basename(path), where))
    return bad


def main():
    return sum(scan(p) for p in (sys.argv[1:] or [R0]))


if __name__ == '__main__':
    raise SystemExit(1 if main() else 0)
