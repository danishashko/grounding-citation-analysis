"""
10_measure_passages.py
======================
Measure the cited passages that #:~:text= fragments point to.

A fragment usually holds two short markers: the first few words of the cited
passage (textStart) and the last few (textEnd). The passage is everything
between them on the source page, so its length and readability can only be read
from the page itself. Counting the words in the fragment measures the markers.

This script finds both markers in each saved source page and measures the text
from the first to the last.

Needs:
  data/parsed/citations.csv   (03_parse_text_fragments.py)
  data/parsed/page_cache/     (04_scrape_source_pages.py)

Writes:
  data/analysis/passage_lengths.csv, one row per fragment
    status          range    both markers found, passage measured
                    exact    the fragment holds the whole text, no end marker
                    nostart  start marker not found on the saved page
                    noend    end marker not found after the start marker
                    nocache  no saved page
    passage_words   words from the first marker to the last
    full_sentences  sentences in the passage that end in . ! or ?
    clean_start     passage begins at a sentence, heading or list item
    position        start of the passage, 0 = top of the page, 1 = bottom
    flesch          Flesch Reading Ease, passages of 20 words or more

Usage:
    python scripts/10_measure_passages.py
"""

import hashlib
import html
import os
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import textstat

PARSED_DIR = Path(os.environ.get("PARSED_DATA_DIR", "data/parsed"))
ANALYSIS_DIR = Path(os.environ.get("ANALYSIS_DATA_DIR", "data/analysis"))
CACHE_DIR = PARSED_DIR / "page_cache"

WORD = re.compile(r"[\w'’]+")
BOUNDARY = re.compile(r'([.!?:]["”)\]]*\s+|\n\s*(-|\d+\.)?\s*["“(]*)$')
SPLIT = re.compile(r'(?<=[.!?])["”)]*\s+(?=[A-Z0-9“"(])|\n+')
FULL = re.compile(r'[.!?]["”)\]]*$')


def norm(word):
    return re.sub(r"['’]", "", word.lower())


def tokens(text):
    return [norm(w) for w in WORD.findall(text) if norm(w)]


def page_text(url):
    path = CACHE_DIR / f"{hashlib.md5(url.encode()).hexdigest()}.md"
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)  # images
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links to their text
    return re.sub(r"[*_#`|>]+", " ", html.unescape(text))


def marker_splits(fragment):
    """Every way to split the fragment into start and end marker, likeliest first."""
    text = str(fragment).split("#:~:text=")[-1].split("&text=")[0]
    prefix = re.match(r"^(.*?)-,(.*)$", text, re.S)
    if prefix and prefix[1]:
        text = prefix[2]
    commas = [m.start() for m in re.finditer(",", text)]
    commas.sort(
        key=lambda p: (
            text[p + 1 : p + 2] == " " or text[p + 1 : p + 4] == "%20",
            bool(re.match(r"\d,\d", text[p - 1 : p + 2])),
            abs(len(tokens(text[:p])) - 5),
        )
    )
    return text, [(text[:p], text[p + 1 :]) for p in commas]


def measure(job):
    url, rows = job
    empty = (None,) * 5
    raw = page_text(url)
    if raw is None:
        return [(i, "nocache", *empty) for i, _ in rows]
    words = [(norm(m.group()), m.start(), m.end()) for m in WORD.finditer(raw)]
    words = [w for w in words if w[0]]
    toks = [w[0] for w in words]
    index = {}
    for n, tok in enumerate(toks):
        index.setdefault(tok, []).append(n)

    def find(query, after):
        for i in index.get(query[0], []):
            if i >= after and toks[i : i + len(query)] == query:
                return i
        return -1

    out = []
    for i, fragment in rows:
        text, splits = marker_splits(fragment)
        hit, status = None, "nostart"
        for a, b in splits:
            start, end = tokens(a), tokens(b)
            if not start or not end:
                continue
            s = find(start, 0)
            if s < 0:
                continue
            status = "noend"
            e = find(end, s + len(start))
            if e >= 0:
                hit = (s, e + len(end), "range")
                break
        if not hit and status != "noend":  # one phrase, with or without a comma in it
            whole = tokens(text)
            s = find(whole, 0) if whole else -1
            if s >= 0:
                hit = (s, s + len(whole), "exact")
        if not hit:
            out.append((i, status, *empty))
            continue
        s, e, status = hit
        passage = raw[words[s][1] : words[e - 1][2]]
        # include the closing punctuation so the last sentence counts as finished
        tail = re.match(r'[\s"”’)\]]{0,4}[.!?]["”)\]]*', raw[words[e - 1][2] :])
        before = raw[max(0, words[s][1] - 8) : words[s][1]]
        flat = re.sub(r"\s*\n+\s*", ". ", passage)
        flat = re.sub(r"([.!?:;,])\. ", r"\1 ", flat)
        parts = SPLIT.split((passage + (tail[0] if tail else "")).strip())
        out.append(
            (
                i,
                status,
                e - s,
                sum(bool(FULL.search(p.strip())) for p in parts if p),
                s == 0 or bool(BOUNDARY.search(before)),
                round(s / len(toks), 4),
                round(textstat.flesch_reading_ease(flat), 3) if e - s >= 20 else None,
            )
        )
    return out


def main():
    df = pd.read_csv(PARSED_DIR / "citations.csv", low_memory=False)
    df = df[(df["has_text_fragment"] == True) & df["fragment_raw"].notna()]  # noqa: E712
    jobs = [(url, list(zip(g.index, g["fragment_raw"]))) for url, g in df.groupby("citation_url_clean")]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        rows = [r for batch in pool.map(measure, jobs, chunksize=30) for r in batch]
    cols = ["i", "status", "passage_words", "full_sentences", "clean_start", "position", "flesch"]
    res = pd.DataFrame(rows, columns=cols).set_index("i").sort_index()
    out = df[["platform", "citation_url_clean"]].join(res)
    for col in ("passage_words", "full_sentences"):
        out[col] = out[col].astype("Int64")
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(ANALYSIS_DIR / "passage_lengths.csv", index=False)

    print(f"{len(out):,} fragments: {out['status'].value_counts().to_dict()}")
    measured = out[out["status"] == "range"]
    for name, g in [("all", measured), *measured.groupby("platform")]:
        n, fre = g["passage_words"].astype(int), g["flesch"].dropna()
        q1, med, q3 = np.percentile(n, [25, 50, 75])
        print(
            f"{name}: {len(g):,} passages, median {med:.0f} words (middle half {q1:.0f} to {q3:.0f}), "
            f"{(n > 18).mean():.1%} over 18 words, {(g['full_sentences'] >= 2).mean():.1%} with 2+ full sentences, "
            f"{g['clean_start'].astype(bool).mean():.1%} clean start, Flesch median {fre.median():.1f} (n={len(fre):,})"
        )


if __name__ == "__main__":
    main()
