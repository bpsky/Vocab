import re, json, importlib.util, os, sys
# NOTE: requires epub_fulltext.txt (extracted from the book EPUB), which is intentionally NOT committed to this repo for copyright reasons.

TRANS = {'î':'i','é':'e','è':'e','ê':'e','â':'a','ô':'o','û':'u','ç':'c','à':'a','ë':'e','ï':'i','ö':'o','ü':'u','á':'a','í':'i','ó':'o','ú':'u'}
def asci(s):
    s = s.lower()
    for k, v in TRANS.items():
        s = s.replace(k, v)
    return s

t = open('epub_fulltext.txt', encoding='utf-8').read()
pages = [re.sub(r'^\s*Page\s+\d+\s*','',p) for p in t.split('===PAGE===')]
ptoks = []
for p in pages:
    toks = [asci(x) for x in re.findall(r"[A-Za-zÀ-ÿ'\-]+", p.lower())]
    toks2 = set(toks)
    for tk in toks:
        toks2.update(x for x in tk.split('-') if x)
    ptoks.append(sorted(toks2))

IRREG = {'fling':'flung', 'strive':'strove', 'germane':'germaine', 'layman':'laymen', 'laywoman':'laywomen', 'guzzle':'beerguzzling', 'self-imposed':'selfimposed', 'kick start':'kickstart'}

def page_ch(p):
    if p <= 10: return 'TOC'
    if p <= 16: return 'Introduction'
    if p < 59:  n = 1 + sum(1 for t in [25,31,33,37,43,47,51,55] if p >= t)
    elif p < 109: n = 10 + sum(1 for t in [67,72,75,77,79,84,87,89,92,94,98,103,105] if p >= t)
    elif p < 159: n = 24 + sum(1 for t in [114,119,123,126,131,135,137,143,145,147,150,152,156] if p >= t)
    elif p < 187: n = 38 + sum(1 for t in [166,170,173,177,181] if p >= t)
    elif p < 215: n = 44 + sum(1 for t in [192,198,202,204,208,211] if p >= t)
    elif p < 245: n = 51 + sum(1 for t in [220,223,225,227,230,233,236,240] if p >= t)
    elif p < 281: n = 60 + sum(1 for t in [250,252,256,258,261,264,268,271,273,275] if p >= t)
    elif p < 309: n = 71 + sum(1 for t in [288,290,294,297,301,304] if p >= t)
    else:         n = 78 + sum(1 for t in [316,319,323,325,327,330,333,335,338,341,343,346,349,352] if p >= t)
    return f'Ch {n}'

def load_chunks():
    entries = []
    d = 'entries'
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.py'):
            spec = importlib.util.spec_from_file_location(fn[:-3], os.path.join(d, fn))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            entries.extend(mod.ENTRIES)
    return entries

def variants(word):
    w = asci(word).replace("'", "")
    if not w:
        return set()
    cands = {w}
    m = re.split(r"[^a-zà-ÿ]+", asci(word.lower()))
    if ' ' in word and m and len(m[0]) >= 4 and len(m) > 1:
        cands.add(m[0])
    if ' ' in word:
        base = re.split(r"[^a-zà-ÿ]+", asci(word.lower()))[0]
        cands.update([base, base+'ed', base+'s', base+'ing', base+'er', base+'ers'])
    if word.lower() in IRREG:
        cands.add(IRREG[word.lower()])
    if len(w) >= 3 and w[-1] in 'bcdfgjklmnpqrstvz' and w[-2] in 'aeiou' and w[-3] not in 'aeiou':
        c = w + w[-1]
        cands.add(c+'ing'); cands.add(c+'ed'); cands.add(c+'er'); cands.add(c+'ers')
    for suf in ('s','es','ed','d','ing','ly','er','ers','r','rs','ies','ied'):
        cands.add(w + suf)
    if w.endswith('y') and len(w) > 3:
        cands.add(w[:-1]+'ies'); cands.add(w[:-1]+'ied'); cands.add(w[:-1]+'ier'); cands.add(w[:-1]+'iest')
    if w.endswith('e') and len(w) > 3:
        cands.add(w[:-1]+'ing'); cands.add(w+'d')
    if w.endswith('ie') and len(w) > 3:
        cands.add(w[:-2]+'ying')
    for suf in ('ies','ied','ing','ers','es','ed','ly','er','s','d'):
        if w.endswith(suf) and len(w) > len(suf)+2:
            base = w[:-len(suf)]
            cands.add(base)
            if suf in ('ies','ied'):
                cands.add(base[:-1]+'y')
    return cands

entries = load_chunks()
problems = []
for chapter, word, pos, hindi in entries:
    vs = variants(word)
    found = [i for i, toks in enumerate(ptoks) if i > 10 and any(v in toks for v in vs)]
    if not found:
        problems.append((chapter, word, "NOT-IN-BOOK"))
        print(f"NOT-IN-BOOK: {chapter} | {word}")
    else:
        chaps = set(page_ch(p) for p in found)
        ok = chapter in chaps
        if not ok:
            problems.append((chapter, word, f"mismatch {sorted(chaps)}"))
            print(f"MISMATCH: {chapter} | {word} | in {sorted(chaps)} | first pages {found[:6]}")
print(f"\n{len(entries)} entries checked; {len(problems)} problems")
