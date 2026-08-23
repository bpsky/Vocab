#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Anki deck (.apkg) + CSV/Excel backups from the curated entries.

v2: adds Devanagari pronunciation field + night-mode card styling.
"""
import os, re, json, importlib.util
import genanki

BOOK = "How to Talk to Anyone"

PRON = json.load(open('pron.json', encoding='utf-8'))

PART_TITLE = {
    "Introduction": "Introduction: How to Get Anything You Want from Anybody",
    "Part 1": "Part One — How to Intrigue Everyone Without Saying a Word",
    "Part 2": "Part Two — How to Know What to Say After You Say “Hello”",
    "Part 3": "Part Three — How to Talk Like a VIP",
    "Part 4": "Part Four — How to Be an Insider in Any Crowd",
    "Part 5": "Part Five — How to Sound Like You’re Peas in a Pod",
    "Part 6": "Part Six — Praise vs. Flattery: The Power of Praise",
    "Part 7": "Part Seven — How to Direct Dial Their Hearts (Phone)",
    "Part 8": "Part Eight — How to Work a Party Like a Politician",
    "Part 9": "Part Nine — How to Break the Most Treacherous Glass Ceiling",
}

def part_of(ch):
    n = int(ch.split()[-1])
    if n <= 9:  return "Part 1"
    if n <= 23: return "Part 2"
    if n <= 37: return "Part 3"
    if n <= 43: return "Part 4"
    if n <= 50: return "Part 5"
    if n <= 59: return "Part 6"
    if n <= 70: return "Part 7"
    if n <= 77: return "Part 8"
    return "Part 9"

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

entries = load_chunks()

def load_enrichment():
    """Load per-word enrichment (synonyms, antonyms, example, mnemonic) keyed by (chapter, word)."""
    enrich = {}
    d = 'enrich'
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.tsv'):
            with open(os.path.join(d, fn), encoding='utf-8') as f:
                for line in f:
                    line = line.rstrip('\n')
                    if not line:
                        continue
                    ch, word, syn, ant, ex, mn = line.split('\t')
                    enrich[(ch, word)] = {'syn': syn, 'ant': ant, 'ex': ex, 'mn': mn}
    return enrich

ENRICH = load_enrichment()

# ---- Anki model (v2) ----
model_id = 1767110002
CSS = """
.card {
  background: #fffdf7;
  color: #222;
  font-family: Georgia, 'Noto Serif', serif;
}
.wrap { text-align: center; margin-top: 26px; padding: 0 10px; }
.chapter { font-size: 13px; color: #9a8f7d; margin-bottom: 8px; letter-spacing: .04em; }
.word { font-size: 36px; font-weight: 700; color: #1a1a2e; line-height: 1.25; }
.pron { font-size: 21px; color: #0f7a8a; margin-top: 8px;
        font-family: 'Noto Sans Devanagari', 'Mangal', sans-serif; }
.pos { font-size: 14px; color: #8a8a8a; margin-top: 5px; font-style: italic; }
.hindi { font-size: 27px; color: #0f4c5c; line-height: 1.55; text-align: center; padding: 0 10px;
         font-family: 'Noto Sans Devanagari', 'Mangal', sans-serif; }
.meta { font-size: 12px; color: #a29b8a; margin-top: 14px; text-align: center; }
hr { border: none; border-top: 1px solid #e6dfcc; margin: 16px 8px; }
.extras { text-align: left; max-width: 480px; margin: 10px auto 0; padding: 0 14px;
          font-family: Georgia, 'Noto Serif', 'Noto Sans Devanagari', serif; }
.row { margin: 7px 0; font-size: 16px; line-height: 1.5; color: #333; }
.lbl { font-size: 11px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase;
       color: #9a8f7d; display: block; margin-bottom: 1px; }
.syn { color: #1e6f50; }
.ant { color: #a04545; }
.ex  { color: #444; font-style: italic; }
.mn  { background: #f4efdf; border-left: 3px solid #c9a95c; border-radius: 0 8px 8px 0;
       padding: 8px 10px; margin-top: 10px; font-size: 15.5px; line-height: 1.5; color: #5a4a25; }
.mn .lbl { color: #b0893a; margin-bottom: 2px; }

/* ---- Night mode (Anki) ---- */
.card.nightMode { background: #121216; color: #e8e6e3; }
.nightMode .chapter { color: #8f8f96; }
.nightMode .word { color: #f2ede0; }
.nightMode .pron { color: #7fd0c9; }
.nightMode .pos { color: #9a9aa3; }
.nightMode .hindi { color: #8fd8c4; }
.nightMode .meta { color: #7c7c85; }
.nightMode hr { border-top-color: #33333b; }
.nightMode .row { color: #cfcdc8; }
.nightMode .lbl { color: #8f8f96; }
.nightMode .syn { color: #86c9a8; }
.nightMode .ant { color: #d99090; }
.nightMode .ex  { color: #b9b7b1; }
.nightMode .mn  { background: #1d1b14; border-left-color: #8a6f35; color: #d8c48d; }
.nightMode .mn .lbl { color: #a98d4a; }

/* ---- Night mode (system / newer Anki) ---- */
@media (prefers-color-scheme: dark) {
  .card { background: #121216; color: #e8e6e3; }
  .chapter { color: #8f8f96; }
  .word { color: #f2ede0; }
  .pron { color: #7fd0c9; }
  .pos { color: #9a9aa3; }
  .hindi { color: #8fd8c4; }
  .meta { color: #7c7c85; }
  hr { border-top-color: #33333b; }
  .row { color: #cfcdc8; }
  .lbl { color: #8f8f96; }
  .syn { color: #86c9a8; }
  .ant { color: #d99090; }
  .ex  { color: #b9b7b1; }
  .mn  { background: #1d1b14; border-left-color: #8a6f35; color: #d8c48d; }
  .mn .lbl { color: #a98d4a; }
}
"""

QFRONT = (
    "<div class='wrap'>"
    "<div class='chapter'>{{Chapter}}</div>"
    "<div class='word'>{{Word}}</div>"
    "<div class='pron'>{{Pron}}</div>"
    "<div class='pos'>{{Pos}}</div>"
    "</div>"
)
QBACK = (
    "{{FrontSide}}"
    "<hr>"
    "<div class='hindi'>{{Hindi}}</div>"
    "<div class='extras'>"
    "{{#Synonyms}}<div class='row'><span class='lbl'>Synonyms</span><span class='syn'>{{Synonyms}}</span></div>{{/Synonyms}}"
    "{{#Antonyms}}<div class='row'><span class='lbl'>Antonyms</span><span class='ant'>{{Antonyms}}</span></div>{{/Antonyms}}"
    "{{#Example}}<div class='row'><span class='lbl'>Example</span><span class='ex'>{{Example}}</span></div>{{/Example}}"
    "{{#Mnemonic}}<div class='mn'><span class='lbl'>&#128161; Mnemonic</span>{{Mnemonic}}</div>{{/Mnemonic}}"
    "</div>"
    "<div class='meta'>{{Part}} · {{Chapter}} · " + BOOK + "</div>"
)

model = genanki.Model(
    model_id,
    "How to Talk to Anyone — Vocab (EN→HI + pronunciation)",
    fields=[
        {"name": "Word"},
        {"name": "Pron"},
        {"name": "Pos"},
        {"name": "Hindi"},
        {"name": "Synonyms"},
        {"name": "Antonyms"},
        {"name": "Example"},
        {"name": "Mnemonic"},
        {"name": "Chapter"},
        {"name": "Part"},
    ],
    templates=[
        {"name": "Word -> Hindi", "qfmt": QFRONT, "afmt": QBACK},
    ],
    css=CSS,
)

deck = genanki.Deck(2018123456, "How to Talk to Anyone: Vocabulary (English → Hindi)")

rows = []
for chapter, word, pos, hindi in entries:
    part = "Introduction" if chapter == "Introduction" else part_of(chapter)
    pron = PRON.get(word, "")
    e = ENRICH[(chapter, word)]
    syn = "" if e['syn'] == "—" else e['syn']
    ant = "" if e['ant'] == "—" else e['ant']
    rows.append((part, chapter, word, pron, pos, hindi, syn, ant, e['ex'], e['mn']))

for i, (part, chapter, word, pron, pos, hindi, syn, ant, ex, mn) in enumerate(rows):
    tag = "Intro" if chapter == "Introduction" else chapter.replace(" ", "")
    note = genanki.Note(
        model=model,
        fields=[word, pron, pos, hindi, syn, ant, ex, mn, chapter, PART_TITLE[part]],
        tags=[f"Book::{BOOK.replace(' ', '')}", part.replace(" ", ""), tag],
    )
    deck.add_note(note)

out = "How_to_Talk_to_Anyone_Vocabulary_Hindi.apkg"
genanki.Package(deck).write_to_file(out)
print(f"Wrote {out} with {len(rows)} cards")

# ---- CSV ----
import csv
with open("deck.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Part", "Chapter", "English", "Pronunciation (Hindi)", "Hindi",
                "Synonyms", "Antonyms", "Example", "Mnemonic"])
    for part, chapter, word, pron, pos, hindi, syn, ant, ex, mn in rows:
        w.writerow([part, chapter, word, pron, hindi, syn, ant, ex, mn])
print("Wrote deck.csv")

# ---- XLSX ----
try:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Vocabulary"
    ws.append(["Part", "Chapter", "English", "Pronunciation (Hindi)", "Part of speech",
               "Hindi meaning", "Synonyms", "Antonyms", "Example", "Mnemonic"])
    for part, chapter, word, pron, pos, hindi, syn, ant, ex, mn in rows:
        ws.append([part, chapter, word, pron, pos, hindi, syn, ant, ex, mn])
    wb.save("How_to_Talk_to_Anyone_Vocabulary.xlsx")
    print("Wrote xlsx")
except Exception as e:
    print("xlsx skipped:", e)
