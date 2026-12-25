# Mermaid Diagrams — Source Files

These diagrams are embedded in the article and README using GitHub's native Mermaid rendering.
Copy any diagram block into a `.md` file and GitHub will render it automatically.

---

## Diagram 1: Full Pipeline Architecture

```mermaid
flowchart TD
    A[100 Queries\nqueries.csv] --> B[Bright Data\nAI Mode Scraper\ngd_mcswdt6z2elth3zqr2]
    A --> C[Bright Data\nGemini Scraper]
    B --> D[Raw JSON Snapshots\nai_mode_*.json]
    C --> E[Raw JSON Snapshots\ngemini_*.json]
    D --> F[03_parse_text_fragments.py\nDecodes #:~:text= URLs]
    E --> F
    F --> G[citations.csv\n1 row per citation\nwith passage markers]
    G --> H[04_scrape_source_pages.py\nFetch + position cited passage]
    H --> I[source_pages.csv\nrelative_position 0.0-1.0]
    G --> J[05_analyze_patterns.py\nStatistical tests]
    I --> J
    J --> K[summary_stats.json\nCSV outputs]
    K --> L[06_generate_charts.py]
    L --> M[PNG Charts\nreports/]
```

---

## Diagram 2: Text Fragment URL Anatomy

```mermaid
graph LR
    A["https://healthline.com/nutrition/IF#:~:text=Intermittent%20fasting%20is%20an%20eating%20pattern"]
    A --> B["Base URL\nhttps://healthline.com/nutrition/IF"]
    A --> C["Fragment directive\n#:~:text="]
    A --> D["Encoded passage text\nIntermittent fasting is\nan eating pattern"]
    style C fill:#4285F4,color:#fff
    style D fill:#34A853,color:#fff
```

---

## Diagram 3: Citation Position Hypothesis

```mermaid
graph TD
    subgraph Source Document
        P1["Paragraph 1\n← Cited passages cluster here"]
        P2["Paragraph 2\n← Also frequently cited"]
        P3["Paragraph 3"]
        HR1["---"]
        P4["Middle content\n(rarer citations)"]
        HR2["---"]
        P5["Bottom content\n(rarely cited)"]
    end
    style P1 fill:#34A853,color:#fff
    style P2 fill:#34A853,color:#fff
    style P3 fill:#FBBC05
    style P4 fill:#EA4335,color:#fff,opacity:0.6
    style P5 fill:#EA4335,color:#fff,opacity:0.3
```

---

## Diagram 4: What Gemini Cites That AI Mode Cites Too

394 questions both platforms answered with citations.

```mermaid
flowchart LR
    G["What Gemini cited"] --> A["Same pages, same question: 17% also in AI Mode"]
    G --> B["Same sites, same question: 28% also in AI Mode"]
    G --> C["Same sites, any shared question: 37% also in AI Mode"]
    style B fill:#4285F4,color:#fff
```

---

## Diagram 6: Length of Cited Passages

2,316 passages measured on their source pages. Median 102 words in AI Mode, 26 in Gemini.

```mermaid
graph LR
    A["1-20 words\n107 (4.6%)"]
    B["21-40 words\n430 (18.6%)"]
    C["41-60 words\n428 (18.5%)"]
    D["61-100 words\n358 (15.5%)"]
    E["Over 100 words\n993 (42.9%)"]
    style E fill:#34A853,color:#fff
```
