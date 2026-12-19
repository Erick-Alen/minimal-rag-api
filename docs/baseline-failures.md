# Baseline failure log

I reran the original cosine-only retrieval pipeline and generation prompt against the fictional [workshop guide](../examples/workshop-guide.pdf) and [volunteer brief](../examples/volunteer-brief.txt) in an isolated SQLite index. The run used the local Qwen embedding and chat models and searched both files. The guide has one passage per page. **P1** through **P4** refer to its pages, and **V** refers to the volunteer brief.

This table records 15 observed failures from 20 targeted probes. Many probes use `top_k: 1` deliberately to exercise questions that need evidence from more than one passage. The category identifies the primary failure. The last column records a root-cause hypothesis.

| Query | `top_k` | Category | Observed result | Root-cause hypothesis |
| --- | ---: | --- | --- | --- |
| When do the participant doors open, and how much does a standard ticket cost? | 1 | Retrieval miss | Answered $15 and said walk-ins were unavailable. Cited P2. | P2 contains the price. The 09:00 opening time is in P1. |
| Which room hosts the workshop, and which materials are supplied? | 1 | Unsupported answer | Answered Room 204 and described print tables as supplied materials. Cited P1. | The model treated equipment mentioned in the safety instructions as the supplies listed in P3. |
| What is the full-refund deadline, and where is the step-free entrance? | 1 | Retrieval miss | Answered Cedar Lane and omitted the deadline. Cited P4. | The only slot went to the entrance passage. The refund deadline is in P2. |
| Which room hosts the workshop, and which bus route serves the venue? | 1 | Retrieval miss | Answered North Annex and route 8, omitting the room number. Cited P4. | The venue name and bus route came from P4. Room 204 is in P1. |
| How much is a standard ticket, and what should participants bring? | 1 | Retrieval miss | Answered $15 and said there were no specific items to bring. Cited P2. | The pencil and closed water bottle are listed in P3, outside the context. |
| When does the safety briefing start, and who may operate the heat press? | 1 | Irrelevant context | Answered 08:30 and omitted the heat press rule. Cited V. | The retrieved volunteer briefing refers to a different audience. The participant time and equipment rule are in P1 and P3. |
| What is the cancellation deadline, and where is the accessible restroom? | 1 | Retrieval miss | Answered that the restroom is beside the lobby and omitted the deadline. Cited P4. | The same query needed P2 for the deadline. |
| How many participant places are available, and which bus route stops on Cedar Lane? | 1 | Unsupported answer | Answered one place and bus route 8. Cited P4. | P4 supports the bus route only. The model filled in the capacity, which P2 gives as 24. |
| What kind of water bottle should I bring, and where do I park my bike? | 1 | Retrieval miss | Suggested bringing a bicycle and using the courtyard racks. Cited P4. | The transport passage displaced P3, which states the water bottle requirement. |
| When does participant sign-in close, and when is the last time I can cancel for a full refund? | 1 | Unsupported answer | Said sign-in closes when the workshop fills and gave the correct cancellation deadline. Cited P2. | The answer confused the registration waitlist in P2 with the sign-in deadline in P1. |
| Where do participants check in, and where do volunteers check in? | 1 | Irrelevant context | Assigned Room 102 to both groups. Cited V. | Volunteer check-in was available. The participant desk outside Room 204 required P1. |
| Where are the bike racks, and what is the standard ticket price? | 1 | Retrieval miss | Answered only that the racks are in the courtyard. Cited P4. | The query also required the price from P2. |
| What time does participant check-in open? | 4 | Citation weakness | Answered 09:00 and cited P1. | P1 gives the door opening time and sign-in closing time. It leaves the start of check-in unspecified. |
| Who is the lead volunteer? | 4 | Citation weakness | Answered that the lead volunteer brings a label maker and blue tape. Cited V. | The brief describes the role's duties and gives no name. |
| What is the early-bird ticket price? | 4 | Citation weakness | The application rejected the generation response because citation validation failed. | The guide gives a standard price. The model response failed the citation or abstention contract when the early-bird price was absent. |

Document scope helps with queries about one audience's guide. A larger context budget can cover cross-page questions. The [captured examples](query-examples.md) show both an explicit document scope and a question supported by two pages.
