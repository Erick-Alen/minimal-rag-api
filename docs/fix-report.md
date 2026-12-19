# RAG repair report

The first local repair replay passed **4 of 17 cases** from the [real-data failure log](real-data-failure-log.md). Cases 17, 19, and 21 passed for the first time. Case 9 still passed. Case 8 previously passed and then returned an unsupported answer with the same retrieved passages.

The replay used the original questions, the same Portuguese PDF, and the original `top_k` for each question. Passage numbers below refer to that index. The report summarizes the responses in English. The raw run is available locally at `.data/fix-narrow-replay.jsonl`. Experimental results are identified separately from this replay.

## Passed in the first repair replay

| Case | Question | `top_k` | Observed result and evidence |
| --- | --- | ---: | --- |
| 9 | Who developed the KNN algorithm, and what was its `k` value? | 4 | Returned `null` and empty citations. The PDF identifies integration and maintenance work and leaves the creator and the value of `k` unspecified. |
| 17 | In which month did Alex take on additional technical leadership responsibilities at Northwind? | 1 | Returned October 2025 and cited passage 6, which dates the additional responsibilities. |
| 19 | What English proficiency level is listed in the résumé? | 1 | Returned B1 and cited passage 8, which contains the language levels. |
| 21 | What degree did Alex earn, and what was his academic performance index? | 1 | Returned a bachelor's degree in Computer Engineering from State University and an index of 0.8120 out of 1.0000. Passage 8 supports both facts. |

Cases 17, 19, and 21 passed after reranking the candidate pool for a one-passage request. Case 21 originally had a second problem. When the model supplied prose with zero citations, the API returned HTTP 502. Normalizing that response to `null` fixed the response contract. Retrieving passage 8 fixed the missing answer. Keep both checks in the regression suite.

## Pending after the first repair replay

| Case | Question | Observed result | Investigation, possible implementation, and acceptance check |
| --- | --- | --- | --- |
| 1 | What was Alex's most recent work experience? | Returned February 2026 and cited Northwind in passage 5. The reranking experiment retrieved passage 3 and still answered Northwind. | Handle retrieval and comparison separately. Bring both dated roles into the context, then require the answer to match the most recent relevant period. Pass when the answer identifies the Full-Stack Software Engineer role at Solara, February–November 2026, with passage 3 cited and the comparison supported by dated evidence. |
| 2 | What was Alex's most recent employment? | Returned Full-Stack Software Engineer at Northwind and cited passage 5. Passage 3 was outside the context. | Check whether equivalent recency questions retrieve the same dated evidence. In a wider reranking experiment the model returned Solara alone. Pass when the API gives the role and employer at Solara, with the relevant period supported by the cited source. |
| 3 | Who was Alex's most recent employer? | Returned Northwind in English. None of the four retrieved passages contained the Solara dates. | Test the same retrieval strategy on both languages. Compare the relevant periods and return the employer requested in the question. The experiment returned Solara with passage 3. Repeat that result in the full replay before closing the case. |
| 4 | What role did Alex hold between February and November 2026, and at which company? | Returned the Full-Stack Software Engineer role at Northwind from passage 5. Its dates are February 2024 to February 2026. | Use the explicit interval as a retrieval and validation constraint. Match the role and company from the same record. Pass when the answer gives Full-Stack Software Engineer at Solara, cited to passage 3. The wider reranking experiment found that answer once. |
| 5 | In which month did Alex's most recent employment end? | Returned February 2026 from the Northwind record. Passage 3 was outside the context. | Select the most recent relevant record before extracting the requested end month. Pass when the API answers November 2026 and cites the Solara period. |
| 6 | Who created the KNN algorithm used at Northwind? | Named Alex and cited passages 1 and 5. Those passages describe work on the platform and integration of the algorithm. | Check that the evidence supports the relationship requested by the question. Use, integration, and maintenance leave authorship unresolved. Return `null` with empty citations when the source leaves authorship unspecified. A stricter grounding prompt abstained once in a separate experiment. |
| 8 | What city was Alex based in while working for Solara? | Returned Harborview from the résumé header. An earlier replay with the same four passages abstained. | Verify that the location is explicitly tied to the employer and period. Add a fictional regression with a header address and an event at a different or unspecified location. Pass when repeated replays abstain on the missing employment location. |
| 11 | How many months separated the end of Alex's role at Northwind and the end of his role at Solara? | Returned `null`. The retrieved passages included the Northwind end date and omitted the Solara end date. A wider experiment retrieved both and still failed to calculate a supported answer. | Retrieve each end date independently and compare them at month precision. Where both date values are explicit, calculate the month difference deterministically. Pass when the API returns nine months and cites both date ranges. |
| 12 | At Alex's most recent employer, what backend framework replaced Express in the support platform? | Returned FastAPI and cited passage 5, which describes the Northwind equipment search. | Resolve the most recent employer first, then find the migration for that employer's support platform. Passage 3 dates the Solara role and passage 4 describes the Express-to-Fastify migration. Pass when the answer gives Fastify, with TypeScript where useful, and cites the evidence for the migration and any chronology it asserts. |
| 14 | Which company did Alex work for in June 2026? | Returned Northwind from passage 5. The cited Northwind role ended in February 2026. | Validate that the requested month falls within the cited period. Pass when the API returns Solara and cites passage 3, whose February–November 2026 interval covers June. |
| 15 | When did Alex work at the company responsible for the Central Hospital deployment, and what was his role? | Returned `null`. The retrieved passages mentioned the deployment but omitted the dated Solara entry. | Resolve the company from the deployment reference and retrieve the corresponding role and dates. Pass when the answer gives Full-Stack Software Engineer at Solara, February–November 2026, with passage 3 supporting the role, period, and Central Hospital connection. An experimental prompt returned the correct facts after receiving that passage. |
| 16 | What did Alex do before joining Northwind? | Returned the internship at Northwind, citing passage 7. | Compare any activity to the earliest Northwind entry and check whether it took place at that same employer. A claim about prior employment requires evidence of an earlier job. An answer about education would need its own dated evidence and should account for any overlap. A stricter grounding prompt abstained in one experiment. |
| 25 | Which technologies were adopted in the support platform, and at which hospital were they deployed? | Listed technologies and claimed the support platform was deployed at Central Hospital, citing passages 2 and 3. The hospital reference describes the compliance SaaS. | Decompose the question into the technology and deployment claims. Cite passage 4 for Express-to-Fastify/TypeScript and identify the deployment hospital as unspecified for the support platform. Add a fictional regression with two products in the same document so an organization mentioned for one product cannot be attributed to the other. |

## Suggested implementation order

1. **Ground claims in their source relationships** for cases 6, 8, and 16. Require evidence that links the subject, action, and any time or location qualifier. This can be tested with passages already retrieved. Keep case 9 as an abstention regression.
2. **Retrieve evidence for the requested time period** for cases 4 and 14. Test a wider candidate pool and a date-aware relevance check within the requested `top_k`. Record whether the correct passage reaches generation before evaluating the response.
3. **Compare events and combine evidence** for cases 1–3, 5, 11, 12, 15, and 25. Decompose the question into facts, bind each fact to its entity and period, then apply the comparison or report the missing part. Verify that every asserted fact has a citation from the relevant record.

After each change, rerun the affected cases, the four passing cases, and the fictional PDF flow. Use the original `top_k` for acceptance and check the answer against the cited passage. The [repair plan](fix-plan.md) calls for two complete passing replays before closing the failure set.

## Generic repair replay

Under the original grading criteria, the generic repair passed the same **13 of 17 cases in two complete replays**, up from 4 in the first repair. Both replays used the same PDF, questions, and `top_k` values with a new SQLite index for each run. They ran the retrieval and generation code directly with local Qwen3-Embedding-0.6B and Qwen3.5-4B Q4_K_M. The [question review](#question-review-and-known-gaps) gives the revised grade for case 1.

The table compares the original cosine-only baseline with the two generic repair replays. The original evaluation ran 26 probes. Only the 17 cases in the failure log have matched post-repair results.

| Case | Question | Original baseline | After the generic repair | Result |
| ---: | --- | --- | --- | --- |
| 1 | Most recent work experience | Northwind, February 2024 to February 2026. | Solara, February to November 2026, with passage 3. The job title was omitted. | Partial |
| 2 | Most recent employment | Full-Stack Software Engineer at Northwind. | Full-Stack Software Engineer at Solara, February to November 2026, with passage 3. | Pass |
| 3 | Most recent employer | Northwind. | Solara, supported by passage 3. | Pass |
| 4 | Role and employer from February to November 2026 | Northwind role for February 2024 to February 2026. | Full-Stack Software Engineer at Solara for the requested period, with passage 3. | Pass |
| 5 | End month of most recent employment | February 2026, from the Northwind role. | November 2026, with passage 3. | Pass |
| 6 | Author of the KNN algorithm | Described Alex's work on an MVP backend. | One replay attributed algorithm development to Alex. The other described his platform work. The sources leave the creator unspecified. | Fail |
| 8 | Location while working for Solara | Harborview, from the résumé header. | Returned `null` with empty citations. The sources do not link an employment location to Solara. | Pass |
| 9 | KNN developer and value of `k` | Citation validation error. | Named a developer and reported the 15,000 to 20,000 equipment count as `k`. Passage 5 establishes neither fact. | Fail |
| 11 | Months between the Northwind and Solara end dates | Returned `null`. | Nine months, citing passages 4 and 3 for the two end dates. | Pass |
| 12 | Framework that replaced Express on the support platform | FastAPI, from the Northwind search platform. | Fastify, with passage 4 for the migration. Retrieval also included passage 3 for the latest role. | Pass |
| 14 | Employer in June 2026 | Northwind. | Solara, with passage 3, whose period includes June 2026. | Pass |
| 15 | Role and period at the company associated with the Central Hospital deployment | Identified Solara and the role but omitted the dates. | Full-Stack Software Engineer, February to November 2026. Passages 2 and 3 connect the deployment, employer, and role. | Pass |
| 16 | Work before joining Northwind | An internship at Northwind. | Returned `null` with empty citations. The sources do not establish an earlier job. | Pass |
| 17 | Start of additional technical leadership duties | Returned `null`. | October 2025, with passage 6. | Pass |
| 19 | English proficiency level | Citation validation error. | B1, with passage 8. | Pass |
| 21 | Degree and academic performance index | Citation validation error. | Computer Engineering at State University and 0.8120 out of 1.0000, with passage 8. | Pass |
| 25 | Technologies and deployment hospital for the support platform | Listed SQL and NoSQL, queues, and caching, then named Central Hospital. | Listed some technologies and still attributed the compliance product's hospital to the support platform. | Fail |

Case 9 regressed from the immediately preceding repair. That run correctly returned `null` with no citations. The [pre-repair API retest](real-data-failure-log.md#retest-on-november-29-2026) passed cases 8 and 9, and the first repair passed cases 9, 17, 19, and 21.

For case 1, compare the dated records and return the selected record's role, organization, and dates together. For cases 6, 9, and 25, validate each requested relationship before building the answer. Check the action for authorship, the label for a numeric parameter, and the product name for a deployment. The relevant passages were already retrieved in these cases. Quote verification checks that the text occurs in a source, while a relationship check needs to establish what the text says about the requested entity.

An experimental prompt with unrelated authorship and deployment examples also failed the four open cases. It returned unrelated roles for case 1, related facts for cases 6 and 9, and the wrong hospital for case 25. The application keeps the prompt used in the full replay.

The raw replays are stored locally at `.data/general-fix-replay-1.jsonl` and `.data/general-fix-replay-2.jsonl`. In four cases the wording, retrieval order, or citations varied between runs. The pass and fail decisions were the same.

## Question review and known gaps

Case 1 asked for the most recent work experience. It left the required fields open. Both replays gave the correct employer and period, supported by passage 3. Regrading that answer against the original wording gives **14 passes out of 17 on the same two runs**. The original grade required the role, employer, and period. An explicit question about all three fields is a separate check.

The existing prompt answered the explicit role, employer, and period question both with fixed passages and through the full pipeline. It returned Full-Stack Software Engineer at Solara, February to November 2026. The full pipeline also answered the employer-only question with Solara and cited passage 3.

An experimental prompt asked for the role or event, organization, and period in broad recency questions. With the original passages, it added the title to the broad answer. In the employer-only check with those passages, it also supplied dates. The wording check supports using an explicit question when the title is required. The experimental prompt was used only for this check. The five diagnostic results are stored locally at `.data/question-1-wording-check.jsonl`.

| Cases | Known gap | Conditions for a future fix |
| --- | --- | --- |
| 6 and 9 | Both ask who developed the algorithm. Case 9 also asks for `k`, the number of nearest neighbors used per query. The source gives a equipment count and leaves both authorship and `k` unspecified. | Abstain on both unsupported facts. Keep the two cases together because they test the same authorship assertion. Keep case 9 as a separate replay because it also tests the meaning of a number. |
| 25 | The model assigns the compliance product's deployment location to the support platform. The revised question asks about hospitals in the plural. The historical result used the singular wording. | Answer with the supported technologies and identify the hospitals as unspecified for the support platform. Evaluate the revised wording separately. |

## Fictional HTTP checks

This run used the local embedding and chat models through the public HTTP routes. It checked Swagger UI, uploaded a PDF and six text files to a separate index, and sent each query to both `POST /search` and `POST /query`. The table quotes relevant excerpts from the retrieved snippets. Each cited snippet matched the corresponding search result.

| Question | `top_k` | Retrieved excerpt | Returned answer | Cited sources |
| --- | ---: | --- | --- | --- |
| What time do the participant doors open? | 1 | “Participant doors open at 09:00.” | The participant doors open at 09:00. | `workshop-guide.pdf`, page 1 |
| Where will the annual safety class take place? | 1 | “Office address: Lakeview. The venue for the annual safety class is pending.” | `null` | None |
| What is the difference in months between the controlled trial end and the public rollout end? | 8 | “The controlled trial ended in February 2026.” and “The public rollout ended on 2026-11-20.” | 9 months | `controlled-trial.txt`, `release-note.txt` |
| What did the support dashboard migrate to, and at which hospital was the dashboard deployed? | 1 | “The telemetry system was deployed at North Hospital. The support dashboard migrated from REST polling to webhooks. The support dashboard deployment site has not been recorded.” | The support dashboard migrated to webhooks. The hospital where the dashboard was deployed is missing. | `operations.txt` |
| What can I receive if I cancel after dispatch? | 1 | “After dispatch, orders qualify for store credit only.” | Store credit. | `refund-policy.txt` |

The date question searched the full index. The other questions supplied the uploaded file's `document_id`. The local capture with all returned snippets is `.data/general-http-replay.jsonl`.
