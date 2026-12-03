"""Display conventions for pada words, as in the Rudra pada-pāṭha (mantras/RudraPadaPatha.tex) and
the saṃhitā text at a pause.  Every pada word (and every member of an avagraha split) ends at a pause.

  1. svarita on a long vowel at a pause (also with a final ः / consonant), or before a conjunct -> ᳚
        म॒न्यवे॑ -> म॒न्यवे᳚,  सु-मनाः॑ -> सु-मनाः᳚,  श॒ल्याना॑म् -> श॒ल्याना᳚म्,  अश्वे॑भ्यः -> अश्वे᳚भ्यः
  2. svarita on a short vowel closed by a final म् -> ᳚ written after the म्   (इषु॑म् -> इषुम्᳚)
     (final न् takes ॑ after it: अहीन्॑ ; final त्/क् keep ॑ on the vowel: जग॑त्)
  3. svarabhakti: an anudātta before र् + श/ष/स/ह (+ vowel, not a conjunct) or र् + ऋ is repeated
     on the र्  (ब॒र्हिः -> ब॒र्॒हिः; but अ॒व॒र्ष्याय॑)
  4. a final consonant after an anudātta vowel carries ॒ too  (ध॒त्ता॒म् -> ध॒त्ता॒म्॒)
"""
import re

U, A, D = '॑', '॒', '᳚'
LONG = 'ाीूॄेैोौआईऊॠएऐओऔ'
SHORT_V = 'िुृअइउऋ'
C = '[क-हळ]'
END = r'(?=$|[ \-])'
ZWNJ = '‌'


def style_word(w):
    # 1. long vowel + svarita at a pause / before a conjunct
    w = re.sub('([' + LONG + ']ः?)' + U + END, r'\1' + D, w)
    w = re.sub('([' + LONG + '])' + U + '((?:' + C + '्)+)' + END, r'\1' + D + r'\2', w)
    w = re.sub('([' + LONG + '])' + U + '(?=' + C + '्' + C + ')', r'\1' + D, w)
    # 2. short vowel + final म्
    w = re.sub('(' + C + '[' + SHORT_V + ']?|[अइउऋ])' + U + 'म्' + END, r'\1म्' + D, w)
    # 3. svarabhakti
    w = re.sub(A + 'र्(?=[शषसह](?!्)|ऋ)', A + 'र्' + A + ZWNJ, w)
    # 4. final consonant after an anudātta vowel
    w = re.sub('(' + A + '(?:' + C + '्)+)' + END, lambda m: m.group(1) + A, w)
    return w


def style(token):
    return style_word(token)
