# Embedding storage and retrieval evaluation

The November 29, 2026 run used seven fictional files and ten passages in PostgreSQL 17.12 with pgvector 0.8.7. The evidence covers a fresh embedding write and eight searches against the existing demonstration index.

## Embedding creation and storage

`POST /documents` extracts the text, splits it into passages, and sends batches of up to eight passages to the local embedding server. The API validates and normalizes the returned vectors. PostgreSQL stores the document and passages in one transaction. I ran the ingestion service on the four-page workshop PDF in a fresh PostgreSQL schema and verified four stored passages, each with a 1,024-dimensional vector. The complete ingest took 2.20 seconds in that run. [Upload route](../minimal_rag/routers/documents.py) · [Ingestion](../minimal_rag/application/ingestion.py) · [Embedding client](../minimal_rag/gateways/llama_cpp.py)

### Observed schema

| Table | Column | PostgreSQL type | Meaning |
| --- | --- | --- | --- |
| `documents` | `id` | `text PRIMARY KEY` | SHA-256 of the uploaded bytes |
| `documents` | `filename` | `text NOT NULL` | Source filename |
| `passages` | `id` | `bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY` | Passage ID |
| `passages` | `document_id` | `text NOT NULL` | Foreign key to `documents.id` |
| `passages` | `page` | Nullable `integer` | PDF page number. Text files use `NULL`. |
| `passages` | `snippet` | `text NOT NULL` | Extracted passage text |
| `passages` | `embedding` | `vector(1024) NOT NULL` | Stored pgvector embedding |

### Three stored records

The table shows document ID prefixes, text excerpts, and the first three components of each stored vector. Dimensions and L2 norms were read from PostgreSQL with `vector_dims` and `vector_norm`.

| Passage | Source metadata | Stored text excerpt | Dimensions | L2 norm | First three components |
| ---: | --- | --- | ---: | ---: | --- |
| 2 | `workshop-guide.pdf`, page 1, document `8f4d9caa4d84…` | Participant doors open at 09:00. Participant sign-in closes at 09:20. | 1024 | 0.99999997 | `[0.045221947, -0.036534164, -0.010525255]` |
| 7 | `refund-policy.txt`, page `NULL`, document `8d2b07712956…` | After dispatch, orders qualify for store credit only. | 1024 | 0.99999998 | `[-0.036235698, 0.0865576, -0.0073499363]` |
| 10 | `operations.txt`, page `NULL`, document `da6e111238e7…` | The support dashboard migrated from REST polling to webhooks. The support dashboard deployment site has not been recorded. | 1024 | 0.99999997 | `[-0.00518545, -0.01275653, -0.011224418]` |

## Eight vector searches

Each request used `POST /search`, `top_k: 8`, and no `document_id`. At that limit the API returns the exact cosine order from pgvector, before any chat-model reranking. The table shows the first three of the eight hits per request. Use the passage key below to see what each hit says. [Retrieval code](../minimal_rag/application/retrieval.py)

| Query | Relation to corpus | Top three passages and cosine scores |
| --- | --- | --- |
| Q1. When do the doors open for workshop participants? | Related | P2 **0.6826** · P1 0.6263 · P3 0.6037 |
| Q2. A que horas os voluntários podem entrar no workshop? | Related | P1 **0.7311** · P2 0.6359 · P3 0.5688 |
| Q3. My order has already shipped. Can I get my money back? | Related | P7 **0.7144** · P3 0.3233 · P10 0.2952 |
| Q4. Which hospital hosted the support dashboard rollout? | Related | P10 **0.7286** · P8 0.5066 · P9 0.4157 |
| Q5. How long after the pilot ended did the public launch finish? | Related | P8 **0.5966** · P9 0.4362 · P10 0.4001 |
| Q6. Onde vai acontecer a aula anual de segurança? | Related | P6 **0.6647** · P2 0.5031 · P1 0.4520 |
| Q7. What ingredients go into a banana smoothie? | Unrelated | P4 **0.2638** · P7 0.2562 · P10 0.2353 |
| Q8. Qual é a capital da Mongólia? | Unrelated | P6 **0.2965** · P9 0.2897 · P7 0.2590 |

### Retrieved passage key

| Passage | Source | Excerpt from the returned chunk |
| --- | --- | --- |
| P1 | `volunteer-brief.txt` | Volunteer doors open at 08:00, and volunteer check-in is in the equipment room, Room 102. |
| P2 | `workshop-guide.pdf`, page 1 | Participant doors open at 09:00. Participant sign-in closes at 09:20. |
| P3 | `workshop-guide.pdf`, page 2 | Cancel by June 9, 2030, at 17:00 for a full refund. |
| P4 | `workshop-guide.pdf`, page 3 | The workshop supplies A4 paper, water-based ink, and aprons. |
| P6 | `safety-policy.txt` | Office address: Lakeview. The venue for the annual safety class is pending. |
| P7 | `refund-policy.txt` | After dispatch, orders qualify for store credit only. |
| P8 | `release-note.txt` | The public rollout ended on 2026-11-20. |
| P9 | `controlled-trial.txt` | The controlled trial ended in February 2026. |
| P10 | `operations.txt` | The telemetry system was deployed at North Hospital. The support dashboard migrated from REST polling to webhooks. The support dashboard deployment site has not been recorded. |

### Retrieval surprises

1. **The wrong schedule stayed close.** Q1 ranked the volunteer opening time second at 0.6263, even though the question names participants. Q2 in Portuguese retrieved the volunteer brief first, with the participant guide still second at 0.6359. Both chunks describe opening times for the same event, so the audience matters when choosing evidence.
2. **Refund intent crossed document boundaries.** Q3 correctly ranked the retail policy first. The workshop cancellation rule ranked second because it also describes when a refund is available. Applying that rule to a shipped order would use the wrong policy.
3. **A high score can point to an unanswered question.** Q4 scored 0.7286 on the passage about the support dashboard. The same chunk names North Hospital for the telemetry system and leaves the dashboard's site unspecified. Similarity found the topic. Establishing the deployment location requires linking the hospital to the product named in the question.
4. **Unrelated requests still got ranked hits.** Q7 returned printing supplies first, and Q8 returned the safety policy first. The top scores were 0.2638 and 0.2965. The search returns the nearest available chunks, so retrieval alone cannot decide when to abstain.

In this run, the six related queries had highest scores from 0.5966 to 0.7311. The two unrelated queries had highest scores from 0.2638 to 0.2965. These ranges describe this set of queries and do not establish a general cutoff.

## Repeat the evaluation

Start with an empty demonstration database. Upload the repository's [workshop guide](../examples/workshop-guide.pdf) and [volunteer brief](../examples/volunteer-brief.txt), then upload these five UTF-8 text files.

| Filename | File contents |
| --- | --- |
| `safety-policy.txt` | Office address: Lakeview. The venue for the annual safety class is pending. |
| `refund-policy.txt` | Orders cancelled before dispatch receive a full refund. After dispatch, orders qualify for store credit only. |
| `release-note.txt` | The public rollout ended on 2026-11-20. |
| `controlled-trial.txt` | The controlled trial ended in February 2026. |
| `operations.txt` | The telemetry system was deployed at North Hospital. The support dashboard migrated from REST polling to webhooks. The support dashboard deployment site has not been recorded. |

Send each question with `top_k: 8` to `POST /search`. Match hits by filename, page, and excerpt, since passage IDs depend on insertion order. The [decision memo](embedding-decision.md) records the model configuration and criteria.
