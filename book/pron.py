#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convert English words to Devanagari (Hindi) pronunciation.

Uses CMUdict phonemes (ARPABET) -> Devanagari mapping, with a letter-based
fallback for words CMUdict doesn't know.
"""
import json, os, re, importlib.util
import cmudict

CMU = cmudict.dict()

# ---- ARPABET -> Devanagari ----
CONS = {
    'B': 'ब', 'CH': 'च', 'D': 'ड', 'DH': 'द', 'F': 'फ', 'G': 'ग', 'HH': 'ह',
    'JH': 'ज', 'K': 'क', 'L': 'ल', 'M': 'म', 'N': 'न', 'P': 'प', 'R': 'र',
    'S': 'स', 'SH': 'श', 'T': 'ट', 'TH': 'थ', 'V': 'व', 'W': 'व', 'Y': 'य',
    'Z': 'ज़', 'ZH': 'ज़',
}
# matras (after a consonant)
VOW_MATRA = {
    'AA': 'ा', 'AE': 'ै', 'AH': '', 'AO': 'ॉ', 'AW': 'ा\u0909', 'AY': 'ा\u0907',
    'EH': 'े', 'EY': 'े', 'IH': 'ि', 'IY': 'ी', 'OW': 'ो', 'OY': 'ॉ\u0907',
    'UH': 'ु', 'UW': 'ू', 'ER': '',
}
# standalone (word/syllable start)
VOW_STAND = {
    'AA': 'आ', 'AE': 'ऐ', 'AH': 'अ', 'AO': 'ऑ', 'AW': 'आउ', 'AY': 'आइ',
    'EH': 'ए', 'EY': 'ए', 'IH': 'इ', 'IY': 'ई', 'OW': 'ओ', 'OY': 'ऑइ',
    'UH': 'उ', 'UW': 'ऊ', 'ER': 'अर',
}
VOWELS = set(VOW_MATRA.keys())
VOWELS.discard('ER')

def arpabet_to_dev(tokens):
    """Convert a phoneme token list to Devanagari string."""
    # strip stress digits (IH0 -> IH)
    tokens = [t[:-1] if t[-1:].isdigit() else t for t in tokens]
    out = []
    pending = None          # current consonant char (no matra yet)
    i = 0
    n = len(tokens)
    while i < n:
        t = tokens[i]
        if t == 'NG':
            # special: ं + following velar, else ंग
            if i + 1 < n and tokens[i + 1] in ('K', 'G'):
                out.append('ं' + CONS[tokens[i + 1]])
                i += 2
                continue
            if pending is not None:
                out.append(pending + '\u094d')
            pending = 'ंग'
            i += 1
            continue
        if t in CONS:
            if pending is not None:
                out.append(pending + '\u094d')   # virama -> cluster
            pending = CONS[t]
            i += 1
            continue
        if t in VOW_MATRA:
            if t == 'ER':
                # inherent 'a' + र (keep र as pending so next matra attaches)
                if pending is not None:
                    out.append(pending)
                    pending = 'र'
                else:
                    out.append('अ')
                    pending = 'र'
            elif pending is not None:
                out.append(pending + VOW_MATRA[t])
                pending = None
            else:
                out.append(VOW_STAND[t])
            i += 1
            continue
        # unknown token: skip
        i += 1
    if pending is not None:
        out.append(pending)
    return ''.join(out)

# ---- letter-based fallback (approximate Indian-English style) ----
DIGRAPH = [
    ('tion', 'शन'), ('sion', 'शन'), ('ture', 'चर'), ('sure', 'शर'),
    ('cious', 'शस'), ('tious', 'शस'), ('ious', 'यस'), ('ous', 'स'),
    ('ph', 'फ'), ('sh', 'श'), ('th', 'थ'), ('ch', 'च'), ('gh', 'ग'),
    ('ck', 'क'), ('qu', 'क्व'), ('wh', 'व'), ('ng', 'ंग'),
    ('oo', 'ऊ'), ('ee', 'ई'), ('ea', 'ई'), ('ai', 'ए'), ('au', 'ऑ'),
    ('oi', 'ऑइ'), ('oy', 'ऑइ'), ('ou', 'आउ'), ('ow', 'आउ'),
    ('igh', 'आइ'), ('ei', 'ए'), ('ie', 'ई'), ('ue', 'यू'), ('oa', 'ो'),
]
VOW_SINGLE = {
    'a': 'अ', 'e': 'ए', 'i': 'इ', 'o': 'ओ', 'u': 'अ',
    'y': 'य',
}
CON_SINGLE = {
    'b': 'ब', 'c': 'क', 'd': 'ड', 'f': 'फ', 'g': 'ग', 'h': 'ह', 'j': 'ज',
    'k': 'क', 'l': 'ल', 'm': 'म', 'n': 'न', 'p': 'प', 'q': 'क', 'r': 'र',
    's': 'स', 't': 'ट', 'v': 'व', 'w': 'व', 'x': 'क्स', 'z': 'ज़',
}

def fallback_dev(word):
    """Approximate letter-based transliteration (used only for rare words)."""
    w = word.lower().replace("'", "")
    if not w:
        return ''
    out = []
    i = 0
    n = len(w)
    while i < n:
        # long digraphs first
        matched = False
        for dg, val in DIGRAPH:
            if w.startswith(dg, i):
                out.append(val)
                i += len(dg)
                matched = True
                break
        if matched:
            continue
        ch = w[i]
        nxt = w[i + 1] if i + 1 < n else ''
        if ch in VOW_SINGLE:
            v = VOW_SINGLE[ch]
            # a -> आ if next is consonant and word-final single ("sofa"), or "a_" etc.
            if ch == 'a' and i == n - 1:
                v = 'आ'
            elif ch == 'a' and nxt == 'r':
                v = 'आ'
            elif ch == 'e' and nxt == 'r':
                v = 'अ'
            out.append(v)
        elif ch in CON_SINGLE:
            c = CON_SINGLE[ch]
            if ch == 'c' and nxt in 'ei':
                c = 'स'
            elif ch == 'g' and nxt in 'ei':
                c = 'ज'
            out.append(c)
            if nxt and nxt not in 'aeiouy' and nxt not in 'rh' :
                pass  # keep clusters loose
        elif ch == 'u':
            out.append('यू' if nxt == 'e' else 'उ')
        else:
            out.append(ch)
        i += 1
    return ''.join(out)

# ---- multiword / hyphen handling ----
def normalize_word(word):
    w = word.lower().strip()
    # strip accents
    for a, b in [('î', 'i'), ('é', 'e'), ('è', 'e'), ('ê', 'e'), ('â', 'a'),
                 ('ô', 'o'), ('û', 'u'), ('ç', 'c'), ('à', 'a'), ('ë', 'e'),
                 ('ï', 'i'), ('ö', 'o'), ('ü', 'u'), ('á', 'a'), ('í', 'i'),
                 ('ó', 'o'), ('ú', 'u')]:
        w = w.replace(a, b)
    w = re.sub(r'[^a-z\'\- ]', '', w)
    return w

# ---- curated overrides (hand-written Devanagari) for words CMUdict lacks
#      or whose phoneme mapping looks unnatural in Hindi ----
OVERRIDES = {
    'cliquish': 'क्लीकिश',
    'eyeshot': 'आइशॉट',
    'sycophant': 'साइकफ़ैंट',
    'holograph': 'होलोग्राफ़',
    "maître d'": 'मैट्रे डी',
    'hangdog': 'हैंगडॉग',
    'magnificence': 'मैग्निफिसेंस',
    'incongruence': 'इनकॉंग्रुअन्स',
    'crinkle': 'क्रिंकल',
    'unself-conscious': 'अनसेल्फ-कॉन्शस',
    'semiformal': 'सेमीफॉर्मल',
    'esp': 'ई-एस-पी',
    'perfunctorily': 'परफंक्टरिली',
    'piste': 'पीस्ट',
    'whirr': 'व्हर',
    'tousled': 'टाउज़ल्ड',
    'gesticulate': 'जेस्टिक्युलेट',
    'enthrall': 'एन्थ्रॉल',
    'hearken': 'हार्कन',
    'beeline': 'बीलाइन',
    'scintillating': 'सिंटिलेटिंग',
    'unbaited': 'अनबेटेड',
    'unerring': 'अनएरिंग',
    'snippy': 'स्निपी',
    'monosyllabic': 'मोनोसिलैबिक',
    'pasty': 'पेस्टी',
    'overworn': 'ओवरवॉर्न',
    'derriere': 'डेरिएर',
    'paunch': 'पॉंच',
    'megastar': 'मेगास्टार',
    'merriment': 'मेरिमेंट',
    'panicstricken': 'पैनिकस्ट्रिकन',
    'landlubber': 'लैंडलबर',
    'effusiveness': 'इफ्यूसिवनेस',
    'genuflect': 'जेन्युफ्लेक्ट',
    'postpartum': 'पोस्टपार्टम',
    'sparkler': 'स्पार्कलर',
    'neurolinguistic': 'न्यूरोलिंग्विस्टिक',
    'caustically': 'कॉस्टिकली',
    'uproariously': 'अपरोरियसली',
    'brownnose': 'ब्राउननोज़',
    'dauntless': 'डॉन्टलेस',
    'stealthily': 'स्टेल्थिली',
    'peashooter': 'पीशूटर',
    'barefaced': 'बेयरफेस्ट',
    'blither': 'ब्लिदर',
    'crumpet': 'क्रंपेट',
    'hyperventilate': 'हाइपरवेंटिलेट',
    'midsentence': 'मिडसेंटेंस',
    'socializer': 'सोशलाइज़र',
    'proxemics': 'प्रॉक्सेमिक्स',
    'slink': 'स्लिंक',
    'rubberneck': 'रबरनेक',
    'conviviality': 'कन्विवियलिटी',
    'overanxious': 'ओवरएंक्शस',
    'emote': 'इमोट',
    'flub': 'फ्लब',
    'surefire': 'श्योरफायर',
    'pontificator': 'पॉन्टिफिकेटर',
    'fountainhead': 'फाउंटनहेड',
    'psychology': 'साइकोलॉजी',
    'substitute': 'सब्स्टिट्यूट',
    'novice': 'नोविस',
    'jealous': 'जेलस',
    'lorgnette': 'लॉर्न्येट',
    'whatzit': 'वॉटज़िट',
    'jobbeldygook': 'जॉबेल्डीगुक',
    'hobbydygook': 'हॉबीडीगुक',
}

def stem_lookup(w):
    """Try cmudict (all variants); on miss, strip common suffixes and retry."""
    if w in CMU:
        return CMU[w]
    for suf in ('\'s', 's', 'es', 'ies', 'ed', 'ied', 'ing', 'er', 'est', 'ly', 'd'):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            base = w[:-len(suf)]
            if base in CMU:
                return [CMU[base][0] + suffix_tokens(suf)]
            if suf in ('ies', 'ied'):
                base2 = base[:-1] + 'y'
                if base2 in CMU:
                    return [CMU[base2][0] + suffix_tokens(suf)]
    return None

def best_dev_for_part(part):
    """Return best Devanagari for one word part (best = clearest vowel quality)."""
    variants = stem_lookup(part)
    if variants:
        best, best_score = None, -1
        for v in variants:
            d = arpabet_to_dev(v)
            score = vowel_score(d)
            if score > best_score:
                best, best_score = d, score
        return best
    return None

_VOWEL_MARKS = set('ा ि ी ु ू े ै ो ौ ऑ ँ'.split()) | set('अ आ इ ई उ ऊ ए ऐ ओ औ')
def vowel_score(dev):
    """Count explicit vowel marks — favours full forms over reduced/weak ones."""
    return sum(1 for ch in dev if ch in _VOWEL_MARKS)

def suffix_tokens(suf):
    m = {'s': ['Z'], 'es': ['IH0', 'Z'], 'ies': ['IH0', 'Z'], 'ied': ['IH0', 'D'],
         'ed': ['D'], 'ing': ['IH0', 'NG'], 'er': ['ER0'], 'est': ['IH0', 'S', 'T'],
         'ly': ['L', 'IY0'], 'd': ['D']}
    return m.get(suf, [])

def to_dev(word):
    key = word.strip().lower()
    if key in OVERRIDES:
        return OVERRIDES[key]
    w = normalize_word(word)
    if not w:
        return ''
    parts = re.split(r'[ \-]+', w)
    devs = []
    for part in parts:
        if not part:
            continue
        d = best_dev_for_part(part)
        if d:
            devs.append(d)
        else:
            devs.append(fallback_dev(part))
    return ' '.join(devs)

if __name__ == '__main__':
    tests = ["resuscitate", "through", "queue", "colonel", "enough", "psychology",
             "maître d'", "tit for tat", "weather vane", "gobbledygook",
             "epoxy", "lorgnette", "Whatzit", "jobbeldygook", "knee-jerk",
             "come-hither", "ho-hum", "time-honored", "self-effacing",
             "smither eens", "phenylethylamine", "clairvoyant", "chicanery",
             "zenith", "equilibrium", "charisma", "grapevine", "euphemism",
             "congeniality", "unpretentious", "inconspicuous"]
    for t in tests:
        print(f"{t:22s} -> {to_dev(t)}")
