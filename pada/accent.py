"""Svara (accent) analysis.

Marking (Taittiriya, as in both pada and gold):  ॒ (SLP '_') anudatta,  ॑ ('^') svarita,
᳚ ('"') svarita variant;  unmarked = udatta, or pracaya after a svarita.

decode() turns marks into underlying per-vowel accents:
    U udatta, A anudatta (incl. pracaya), S svarita (independent), s svarita (dependent)
encode() is the inverse (marking rules).  compare.py-style use: decode pada words and gold,
align vowels, report disagreements.
"""
import re
from translit import to_slp

VOWELS = 'aAiIuUfFxXeEoO'
MARKS = '^_"'


def vowels_marks(slp):
    """[(vowel, marks, start, end)] for an SLP string with accents."""
    out = []
    for m in re.finditer('[' + VOWELS + ']', slp):
        out.append([m.group(), '', m.start(), m.end()])
    for m in re.finditer('[' + re.escape(MARKS) + ']', slp):
        k = None
        for i, v in enumerate(out):
            if v[2] < m.start():
                k = i
            else:
                break
        if k is not None and m.group() not in out[k][1]:
            out[k][1] += m.group()
    return [tuple(v) for v in out]


def decode(marks, reset=None, ambiguous=False):
    """marks: list of mark strings per vowel. reset: set of indices where a new
    'sentence' starts (pada word / pause). Returns accent letters.
    ᳚ is an ordinary svarita (written on a long vowel before a conjunct).  An unmarked run
    after a svarita is pracaya, except that its last vowel is udatta when the run is followed
    by a (dependent) svarita.  The notation cannot tell pracaya from udatta in such a run
    (a svarita before an udatta is written ॒): with ambiguous=True those vowels are 'P'."""
    reset = reset or set()
    acc = []
    state = 'start'      # start | A | U | sv (after svarita: pracaya zone)
    run = []
    for i, mk in enumerate(marks):
        if i in reset:
            state = 'start'
            run = []
        if '_' in mk:
            if ambiguous and state == 'sv':
                for j in run:
                    acc[j] = 'P'
                a = 'P'
            else:
                a = 'A'
            state = 'A'
            run = []
        elif '^' in mk or '"' in mk:
            if state == 'sv' and run:
                acc[run[-1]] = 'U'       # svarita, U (unmarked), dependent svarita
                state = 'U'
                if ambiguous:
                    for j in run[:-1]:
                        acc[j] = 'P'
            a = 's' if state == 'U' else 'S'
            state = 'sv'
            run = []
        else:
            if state == 'sv':
                a = 'A'          # pracaya (or an udatta: resolved above)
                run.append(i)
            else:
                a = 'U'
                state = 'U'
        acc.append(a)
    return acc


def encode(acc, reset=None):
    """Inverse of decode: underlying accents (U/A/S) -> marks ('' / '_' / '^').
    TS conventions: anudatta before an udatta/svarita is ॒; an anudatta after an udatta is
    a (dependent) svarita ॑, but is written ॒ when an udatta follows it; after a svarita,
    anudattas are pracaya (unmarked) up to the one before the next udatta/svarita."""
    reset = reset or set()
    n = len(acc)
    marks = [''] * n
    state = 'start'
    for i, a in enumerate(acc):
        if i in reset:
            state = 'start'
        nxt = acc[i + 1] if i + 1 < n and (i + 1) not in reset else None
        if a == 'U':
            state = 'U'
        elif a == 'S':
            marks[i] = '^'
            state = 'sv'
        else:  # A
            if nxt in ('U', 'S'):
                marks[i] = '_'
                state = 'A'
            elif state == 'U':
                marks[i] = '^'
                state = 'sv'
            elif state == 'sv':
                marks[i] = ''            # pracaya
            else:
                marks[i] = '_'
                state = 'A'
    return marks
