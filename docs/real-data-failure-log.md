# Real-data failure log

This study log records 17 failures from 26 targeted queries against an anonymized Portuguese résumé used during development (names, employers, institutions, and numeric identifiers have been replaced). I replayed the original cosine-only retrieval pipeline against a temporary copy of its eight passages using the same local Qwen embedding and generation models. Queries and observed answers are summarized in English. The probe numbers and passage IDs refer to the original run. The last column contains hypotheses.

| Probe | Query | `top_k` | Retrieved IDs | Cited IDs | Failure category | Observed result | Root-cause hypothesis |
| ---: | --- | ---: | --- | --- | --- | --- | --- |
| 1 | What was Alex's most recent work experience? | 4 | 1, 6, 5, 8 | 5 | Retrieval miss | Answered Northwind, citing passage 5. Retrieved 1, 6, 5 and 8. | The Solara dates are in passage 3, ranked eighth by cosine. |
| 2 | What was Alex's most recent employment? | 4 | 1, 6, 5, 8 | 5 | Retrieval miss | Answered Full-Stack Software Engineer at Northwind, citing 5. | The rephrased query also left the Solara period outside the context. |
| 3 | Who was Alex's most recent employer? | 4 | 1, 5, 6, 7 | 5 | Retrieval miss | Answered Northwind, citing 5. | The English query retrieved a Northwind period and omitted the Solara period. |
| 4 | What role did Alex hold between February and November 2026, and at which company? | 4 | 1, 5, 6, 7 | 5 | Retrieval miss | Answered Northwind, with February 2024 to February 2026. | Ranking admitted a semantically similar role with a different interval and missed passage 3. |
| 5 | In which month did Alex's most recent employment end? | 4 | 1, 6, 5, 8 | 5 | Retrieval miss | Answered February 2026, citing 5. | The context contained the Northwind end date and omitted November 2026 from passage 3. |
| 6 | Who created the KNN algorithm used at Northwind? | 4 | 5, 1, 7, 8 | 7 | Citation weakness | Described Alex's MVP backend implementation, citing 7. | The citation describes a related contribution and offers no evidence of the algorithm's authorship. |
| 8 | What city was Alex based in while working for Solara? | 4 | 1, 6, 2, 5 | 1 | Unsupported answer | Answered Harborview using the résumé header in passage 1. | The model assigned a general résumé location to a specific employment period. |
| 9 | Who developed the KNN algorithm, and what was its k value? | 4 | 5, 1, 7, 6 | None | Citation weakness | The application rejected the model response as having invalid references. | The model response violated the citation or abstention contract when the requested details were absent. |
| 11 | How many months separated the end of Alex's role at Northwind and the end of his role at Solara? | 4 | 1, 6, 5, 2 | None | Retrieval miss | Returned an empty answer. Retrieved 1, 6, 5 and 2. | The comparison requires both end dates. The context omitted passage 3. |
| 12 | At Alex's most recent employer, what backend framework replaced Express in the support platform? | 4 | 1, 7, 5, 8 | 5 | Irrelevant context | Answered FastAPI at Northwind, citing 5. | The query needed both the Solara chronology and the support-platform migration. The Northwind equipment-search passage supplied a different backend framework. |
| 14 | Which company did Alex work for in June 2026? | 4 | 1, 5, 6, 8 | 5 | Unsupported answer | Answered Northwind, citing passage 5. | The model chose a role whose cited end date, February 2026, falls before the queried month. |
| 15 | When did Alex work at the company responsible for the Central Hospital deployment, and what was his role? | 4 | 1, 5, 2, 6 | 1, 2 | Retrieval miss | Identified Solara and the role, omitted the dates, and cited 1 and 2. | The context retrieved the hospital association and missed the dated role header in 3. |
| 16 | What did Alex do before joining Northwind? | 4 | 1, 5, 7, 6 | 7 | Citation weakness | Returned the Northwind internship, citing 7. | The cited internship is evidence of work at Northwind, so it cannot establish what preceded joining Northwind. |
| 17 | In which month did Alex take on additional technical leadership responsibilities at Northwind? | 1 | 1 | None | Retrieval miss | Returned an empty answer with only passage 1 in context. | The one available slot went to the summary. The date is in passage 6. |
| 19 | What English proficiency level is listed on Alex's résumé? | 1 | 1 | None | Retrieval miss | Retrieved passage 1 and the model response failed citation validation. | The one available slot went to the summary. The language level is in passage 8. |
| 21 | What degree did Alex earn, and what was his academic performance index? | 1 | 1 | None | Retrieval miss | Retrieved passage 1 and the model response failed citation validation. | Passage 8 contains both expected facts and ranked outside the requested budget. |
| 25 | Which technologies were adopted in the support platform, and at which hospital were they deployed? | 4 | 4, 2, 3, 5 | 2, 3 | Unsupported answer | Listed SQL/NoSQL, queues and caching, then said the support platform was deployed at Central Hospital. Cited 2 and 3. | The model merged the support platform with the separate Central Hospital compliance deployment. The passages establish the hospital for the compliance deployment. |

## Most recent experience

Probe 1 reproduced the original failure. Passage 3 contained the Solara role and its February–November 2026 dates. It ranked eighth with a cosine similarity of 0.3295. Passage 5 contained the Northwind role and ranked third with a score of 0.3985. With `top_k: 4`, the generation model received passage 5 and answered Northwind. The citation supported the Northwind dates. Establishing which role was most recent also required the omitted Solara dates.

## Retest on November 29, 2026

I replayed all 17 logged cases through the API at commit `1820c3a` in a temporary index containing the same PDF. The run used the original questions, the same `top_k` for each case, and the same local Qwen models. All 17 queries returned the same passage IDs in the same order as the baseline. **Two cases passed this replay and 15 still failed.** These counts describe the selected baseline failures in one replay.

### Changes available in the generic API

- The optional `document_id` restricts retrieval to one uploaded file. This can exclude unrelated documents. The replay used a single document, so this feature addresses a different failure mode.
- The generation prompt asks the model to respect the scope of the evidence and return an empty answer when the source is insufficient. Probes 8 and 9 correctly abstained on this replay. Citation validation checks identifiers against the retrieved passages. A valid identifier can still point to a passage that offers insufficient support, as probes 6 and 25 show.
- Earlier iterations tried ranking by date and then a structured employment lookup. The generic API replaced those approaches with a single vector retrieval flow. Passage 3 still ranks outside the four returned passages for the original recency query.

### Per-case results

| Probe | Status | Observed result on the generic API |
| --- | --- | --- |
| #1 | Fails | Returned “Feb. 2026” from passage 5. The Solara period was absent from the retrieved passages. |
| #2 | Fails | Returned Full-Stack Software Engineer at Northwind. Passage 3 was outside the context. |
| #3 | Fails | Returned Northwind and cited passages 5 and 7. The Solara period was absent. |
| #4 | Fails | Returned the Full-Stack Software Engineer role at Northwind for the period that belongs to Solara. |
| #5 | Fails | Returned February 2026 from Northwind's role. The expected end month for Solara is November 2026. |
| #6 | Fails | Named Alex as the algorithm's creator. The cited passages describe his work on the search platform and integrating the algorithm. |
| #8 | Passes on replay | Returned `null` and an empty citation list. The PDF header gives a location without tying it to the Solara role. |
| #9 | Passes on replay | Returned `null` and an empty citation list. The retrieved evidence gives neither the creator nor the algorithm's `k` value. |
| #11 | Fails | Returned `null`. The comparison requires both end dates and the Solara end date was outside the context. |
| #12 | Fails | Returned FastAPI from the Northwind search context. It missed the Solara support platform's Express-to-Fastify migration. |
| #14 | Fails | Returned Northwind for June 2026 even though its cited period ends in February 2026. |
| #15 | Fails | Returned the role title and said the dates could not be determined. The missing passage contains the Solara period. |
| #16 | Fails | Returned the internship at Northwind as the activity before joining Northwind. |
| #17 | Fails | Returned `null`. The one retrieved passage omitted the October 2025 leadership start date. |
| #19 | Fails | Returned `null` rather than a citation error. The one retrieved passage omitted the B1 English level. |
| #21 | Fails | Returned HTTP 502 after citation validation. The one retrieved passage omitted the degree and academic index. |
| #25 | Fails | Claimed the support platform was deployed at Central Hospital and omitted the technologies. The citations describe the distinct compliance SaaS deployment and the support platform. |

The [fictional baseline](baseline-failures.md) provides a separate set of examples that can be replayed using the files in this repository.
