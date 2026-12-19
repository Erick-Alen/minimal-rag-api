# Chunking and retrieval evaluation

Overlap recovered complete evidence for **13 of 13 answerable questions at rank four**.
Paragraph chunks recovered **12 of 13 under a 256-token source budget**, compared
with 10 for either word-window strategy. The production default is the
100-word window with 25-word overlap.

## Strategies

| Strategy | Boundary rule |
| --- | --- |
| Fixed | Split into consecutive windows of up to 100 words. |
| Overlap | Use 100-word windows and advance 75 words per chunk. Neighboring windows share up to 25 words. |
| Paragraph | Split at blank lines and keep each paragraph together up to 100 words. Split longer paragraphs into nonoverlapping 100-word windows. |

## Method

One local run on December 14, 2026 used Qwen3-Embedding-0.6B Q8_0 via
llama.cpp and exact cosine ranking in PostgreSQL 18.7 with pgvector 0.8.1.
Each strategy indexed the same five fictional text documents in a fresh
schema, with identical embeddings settings and query vectors. The corpus
contains English and Portuguese. It includes a sentence deliberately placed
across a 100-word boundary. The two questions without supporting evidence
remain visible as controls and are excluded from completeness totals.

Complete evidence means that every annotated quote appears intact in one of
the chunks retrieved from the expected document. A multi-part question can
use multiple chunks. This score checks exact source evidence. The 256-token
and 512-token budgets take the longest prefix of the cosine ranking that
fits, using the embedding tokenizer and counting source text only. This run
measured retrieval, with no reranking or generated answers.

## Results

| Strategy | Chunks | Indexed words | Intact in index | Top 2 | Top 4 | Top 8 | 256-token budget | 512-token budget | Median tokens in top 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed | 14 | 1,067 | 12/13 | 11/13 | 12/13 | 12/13 | 10/13 | 12/13 | 450 |
| Overlap | 15 | 1,317 | 13/13 | 10/13 | 13/13 | 13/13 | 10/13 | 13/13 | 459 |
| Paragraph | 15 | 1,067 | 13/13 | 12/13 | 12/13 | 13/13 | 12/13 | 12/13 | 341 |

- **Q1 shows a segmentation miss.** The radio-channel sentence crosses word
  100. Fixed windows split it, so increasing retrieval depth cannot recover
  the exact sentence. Overlap and paragraph both put an intact copy first.
- **Q3 shows a ranking miss.** The public opening time is intact in the
  paragraph index at rank five. In the overlapping windows it is rank one.
- **Q8 shows a depth trade-off.** Paragraph chunks find both opening times in
  the first two results. Overlap finds the volunteers at rank one and the
  public at rank three.
- **Q14 shows a top-hit trade-off.** The overlap strategy puts a topically
  related field-trial chunk first. Its exact serial-number evidence arrives
  at rank three. Fixed finds it first, and paragraph finds it second.
- **Q9 and Q10 show that cosine search always has neighbors.** The Q9 hits
  discuss a related system, and Q10 asks about a subject outside the corpus.
  Their ranked hits alone cannot establish a supported answer.

This is evidence for the five-document fixture. Corpus size, source format,
query distribution, and reranking can change the trade-offs. The original
[parameter benchmark](rag-parameter-benchmark.md) also evaluates token-sized
windows and includes a small answer-generation check.

## Boundaries in the five source documents

Each entry lists zero-based, end-exclusive word spans. The
[full capture](evidence/chunking-capture.json) contains the complete text of
every chunk for each strategy. The original paragraphs are in the
[corpus fixture](../benchmarks/corpus.json).

| Source | Fixed spans | Overlap spans | Paragraph spans |
| --- | --- | --- | --- |
| clinic-guide.txt | 0–100 · 100–200 · 200–236 | 0–100 · 75–175 · 150–236 | 0–95 · 95–171 · 171–236 |
| oficina-guia.txt | 0–100 · 100–200 · 200–223 | 0–100 · 75–175 · 150–223 | 0–83 · 83–154 · 154–223 |
| oficina-equipe.txt | 0–100 · 100–200 | 0–100 · 75–175 · 150–200 | 0–76 · 76–142 · 142–200 |
| field-trial.txt | 0–100 · 100–200 · 200–207 | 0–100 · 75–175 · 150–207 | 0–81 · 81–143 · 143–207 |
| rollout-note.txt | 0–100 · 100–200 · 200–201 | 0–100 · 75–175 · 150–201 | 0–82 · 82–135 · 135–201 |

## Query-by-query evidence

Each cell gives the top-ranked chunk ID and the first rank containing each
required quote. All required ranks within 1–4 mean complete evidence at top
four. **Split** means a required quote was absent from the index. **Control**
means the source corpus has no answer. The full capture provides the ranked
top eight with scores and quote annotations.

| Query | Fixed top hit / evidence | Overlap top hit / evidence | Paragraph top hit / evidence |
| --- | --- | --- | --- |
| **Q1** Which radio channel should staff use during the Sunday backup? | `clinic-guide:2` / **Split** | `clinic-guide:2` / 1 | `clinic-guide:2` / 1 |
| **Q2** When does the Harbor Clinic reboot its offline booking system on Tuesdays? | `clinic-guide:1` / 2 | `clinic-guide:1` / 2 | `clinic-guide:1` / 2 |
| **Q3** A que horas o público pode entrar na oficina de impressão? | `oficina-guia:1` / 1 | `oficina-guia:1` / 1 | `oficina-guia:1` / 5 |
| **Q4** Quando os voluntários podem entrar na oficina? | `oficina-equipe:1` / 1 | `oficina-equipe:1` / 1 | `oficina-equipe:2` / 1 |
| **Q5** Qual é o último dia para cancelar a oficina e receber todo o valor de volta? | `oficina-guia:2` / 1 | `oficina-guia:3` / 1 | `oficina-guia:3` / 1 |
| **Q6** What replaced REST polling on the support dashboard? | `rollout-note:2` / 1 | `rollout-note:2` / 1 | `rollout-note:3` / 1 |
| **Q7** What is the difference in months between the end of field trial and the end of public rollout? | `rollout-note:1` / 2, 1 | `rollout-note:1` / 2, 1 | `field-trial:2` / 1, 2 |
| **Q8** A que horas abrem as entradas do público e dos voluntários da oficina? | `oficina-equipe:1` / 2, 1 | `oficina-equipe:1` / 3, 1 | `oficina-equipe:2` / 2, 1 |
| **Q9** At which hospital was the support dashboard deployed? | `rollout-note:2` / Control | `rollout-note:2` / Control | `rollout-note:3` / Control |
| **Q10** O que leva um bolo de cenoura? | `rollout-note:3` / Control | `oficina-guia:3` / Control | `oficina-equipe:1` / Control |
| **Q11** Which light indicates a faulty temperature sensor on the vaccine refrigerator? | `clinic-guide:3` / 1 | `clinic-guide:3` / 1 | `clinic-guide:3` / 1 |
| **Q12** Onde entra quem dá aula e onde entra quem participa da oficina? | `oficina-guia:1` / 1, 1 | `oficina-guia:1` / 1, 1 | `oficina-guia:2` / 2, 2 |
| **Q13** Onde a chave da oficina deve ser devolvida? | `field-trial:3` / 4 | `oficina-equipe:1` / 3 | `oficina-equipe:1` / 2 |
| **Q14** What has to match the case report form before a returned water sensor is cleared for use? | `field-trial:2` / 1 | `field-trial:1` / 3 | `field-trial:1` / 2 |
| **Q15** Which system went live at North Hospital and which system moved to webhooks? | `rollout-note:2` / 1, 1 | `rollout-note:2` / 1, 1 | `rollout-note:3` / 1, 1 |

## Reproduce

Start the local embedding server and PostgreSQL with pgvector using the
[setup instructions](../README.md). The database role needs permission to
create schemas and the extension. Each run cleans up its temporary schemas.

~~~bash
RAG_EMBED_URL=http://127.0.0.1:18081 \
RAG_DATABASE_URL=postgresql://rag:rag@127.0.0.1:15432/rag \
  uv run --locked python -m benchmarks.chunking --output .data/chunking-capture.json
~~~

See the [chunk metadata contract](chunk-metadata.md) for the JSON record,
source lineage, and planned filtering fields.
