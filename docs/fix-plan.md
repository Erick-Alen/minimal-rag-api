# RAG failure repair plan

The [real-data retest](real-data-failure-log.md#retest-on-november-29-2026) is the starting point. Fifteen of the 17 logged cases failed in the generic API. Cases 8 and 9 correctly abstained on that run and serve as regression checks. The PDF and raw responses stay in the local study index and logs. Repository tests use fictional documents to exercise the same failure modes.

| Order | Failure mode | Real cases | Acceptance check |
| --- | --- | --- | --- |
| 0 | Missing replay criteria | All 17 | Run the exact original questions against the same PDF with the original `top_k`. Record retrieval order, answer, HTTP status, citations, and the local model versions. Grade retrieval and answer support independently. |
| 1 | Unsupported claims and invalid abstention | 6, 8, 9, 16, 25, and the response error in 21 | An absent fact stays absent. Unsupported authorship, prior work, and a hospital deployment can't appear as claims. When only part of the question can be answered, cite the supported part and identify the missing information. An omitted answer returns `null` with empty citations. |
| 2 | Evidence missing from a small retrieval budget | 17, 19, 21 | The same `top_k: 1` surfaces the passage with the requested fact. The answer contains October 2025, English B1, or the degree and academic index, respectively, with source citations. |
| 3 | Chronology and questions that combine facts | 1–5, 11, 12, 14, 15 | Retrieve the evidence needed to compare periods and connect facts. The answer cites the relevant dated records and distinguishes roles, companies, and projects. |
| 4 | End-to-end regression | All 17 and the fictional PDF flow | Replay each case, check citations against the PDF, and repeat the complete run before calling a case fixed. Keep the file upload, query, and citation response generic. |

## Acceptance rules

- Mark a case as passing when the answer includes the expected facts and the cited passages support them. Use an empty answer when the requested fact is absent from the source. A safer response can still fail a test when the answer is present in the PDF and retrieval omitted it.
- Keep the original `top_k` in the acceptance run. A diagnostic with more context can identify a retrieval problem. Record its result separately.
- Use the same API and the same repair for any PDF. Changes should address the failure mode rather than recognizing the subject, employer, dates, or wording of a particular test.

## First implementation

Probe 21 originally returned HTTP 502 because the model wrote that it lacked evidence and supplied no citations. The API now returns `null` when generation supplies no cited answer. The focused test reproduced HTTP 502 before the change. The real API replay verified the empty result with HTTP 200. This change addresses response handling. Recovery of the missing academic details required a separate retrieval fix.

The retrieval change lets the model select one passage from up to eight cosine candidates when `top_k: 1`. Two real replays selected passage 6 for the leadership starting month and passage 8 for the language level and the degree with academic index. The generated answers cited those passages. A broader reranking experiment also exposed unsupported location inference in probe 8. That inference recurred with the original cosine order, so probe 8 needs a grounding repair. The first implementation limits reranking to the one-result case. [Retrieval and reranking guidance](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-information-retrieval#use-reranking)

The full local replay of this block passed probes **9, 17, 19, and 21**. The other 13 cases remain open. Probe 8 passed in the earlier baseline replay and failed this time with the same retrieved passages. Include it in the next stage's grounding checks. A separate live check with the fictional guide still returned 09:00 and cited page 1.

The [repair report](fix-report.md) records the exact case status, the expected evidence, and a possible next change for each pending question.

## Complex cases

Giving the model all eight passages in a diagnostic did not produce a grounded answer to the original recency question. A separate grounding prompt correctly abstained on the authorship and prior-work probes, and still conflated the two projects in probe 25. The next repair needs a way to check which evidence supports each requested relationship. For a date comparison, that includes the relevant date for each comparable event. For a multi-part question, report the supported facts and identify the missing parts independently. Keep the tests for the previously passing cases in the replay.

## Generic implementation

Search now reranks up to eight candidates when the requested `top_k` leaves room for selection. A neighboring passage from the same document can fill a remaining slot when the model selects fewer passages than requested. This helps preserve facts that cross a passage boundary while keeping the response within `top_k`.

The model gives a source quote for each claim. The API verifies that each quote occurs in its retrieved passage. For supported month-difference questions, the API also verifies the two date labels and calculates the answer in Python. The same flow supports unrelated documents, including a workshop guide, policies, a trial timeline, and an operations note.

The [repair report](fix-report.md) records the updated results and the cases where the model still draws the wrong conclusion from a source quote.

## Current priorities

Check the wording of case 1 before changing the shared prompt. The broad question passes when the answer identifies the most recent employer and period with evidence. Use a separate question to require the title, employer, and period. When evaluating prompt changes, hold the retrieved passages fixed to isolate generation and run the explicit question through retrieval as well.

Keep cases 6, 9, and 25 as known gaps. Handle cases 6 and 9 together when revisiting authorship, with a separate check that a dataset size cannot serve as a parameter value. Defer the deployment gap in case 25 and keep its revised wording separate from the historical replay. [Question review and known gaps](fix-report.md#question-review-and-known-gaps)
