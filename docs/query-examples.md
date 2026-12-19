# Example queries

These responses were captured from the running API. Upload the fictional [workshop guide](../examples/workshop-guide.pdf) to replay them. The test index also held a [volunteer brief](../examples/volunteer-brief.txt). Each request uses the upload's `document_id` to search only the guide.

Send the same request to `POST /search` for retrieved passages and to `POST /query` for the answer and citations.

## 1. What time do the participant doors open?

```json
{
  "question": "What time do the participant doors open?",
  "document_id": "8f4d9caa4d8460df516e31db6701c93952316a41c60c5990782984b8dda034aa",
  "top_k": 2
}
```

**Retrieved passages**

- `workshop-guide.pdf` · p. 4 · passage 5 · cosine 0.6030
  > Community Print Workshop Fictional participant guide Getting to the workshop The step-free entrance to the North Annex is on Cedar Lane. Bus route 8 stops on Cedar Lane. The accessible restroom is beside the lobby. The venue has no on-site car parking. Bicycle racks are in the courtyard. Follow the signs from the lobby to the participant desk. 4/4
- `workshop-guide.pdf` · p. 1 · passage 2 · cosine 0.5901
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

**Answer**

> 09:00

**Source citations**

- `workshop-guide.pdf` · p. 1 · passage 2
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

## 2. What is the full-refund deadline?

```json
{
  "question": "What is the full-refund deadline?",
  "document_id": "8f4d9caa4d8460df516e31db6701c93952316a41c60c5990782984b8dda034aa",
  "top_k": 2
}
```

**Retrieved passages**

- `workshop-guide.pdf` · p. 2 · passage 3 · cosine 0.4785
  > Community Print Workshop Fictional participant guide Tickets and cancellations A standard participant ticket costs $15. The workshop has 24 participant places. Cancel by June 9, 2030, at 17:00 for a full refund. Later cancellations are non- refundable. The workshop requires advance registration. Walk-ins cannot reserve a place at the door. When the workshop fills, registration moves to the waitlist. 2/4
- `workshop-guide.pdf` · p. 1 · passage 2 · cosine 0.3739
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

**Answer**

> June 9, 2030, at 17:00

**Source citations**

- `workshop-guide.pdf` · p. 2 · passage 3
  > Community Print Workshop Fictional participant guide Tickets and cancellations A standard participant ticket costs $15. The workshop has 24 participant places. Cancel by June 9, 2030, at 17:00 for a full refund. Later cancellations are non- refundable. The workshop requires advance registration. Walk-ins cannot reserve a place at the door. When the workshop fills, registration moves to the waitlist. 2/4

## 3. Which materials are supplied at the workshop?

```json
{
  "question": "Which materials are supplied at the workshop?",
  "document_id": "8f4d9caa4d8460df516e31db6701c93952316a41c60c5990782984b8dda034aa",
  "top_k": 2
}
```

**Retrieved passages**

- `workshop-guide.pdf` · p. 3 · passage 4 · cosine 0.6214
  > Community Print Workshop Fictional participant guide Materials and equipment The workshop supplies A4 paper, water-based ink, and aprons. Participants should bring a pencil and a closed water bottle. Only the facilitator may operate the heat press. Participants may bring a sketch. Keep food away from the print tables. 3/4
- `workshop-guide.pdf` · p. 1 · passage 2 · cosine 0.5169
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

**Answer**

> A4 paper, water-based ink, and aprons

**Source citations**

- `workshop-guide.pdf` · p. 3 · passage 4
  > Community Print Workshop Fictional participant guide Materials and equipment The workshop supplies A4 paper, water-based ink, and aprons. Participants should bring a pencil and a closed water bottle. Only the facilitator may operate the heat press. Participants may bring a sketch. Keep food away from the print tables. 3/4

## 4. Where is the step-free entrance?

```json
{
  "question": "Where is the step-free entrance?",
  "document_id": "8f4d9caa4d8460df516e31db6701c93952316a41c60c5990782984b8dda034aa",
  "top_k": 2
}
```

**Retrieved passages**

- `workshop-guide.pdf` · p. 4 · passage 5 · cosine 0.6364
  > Community Print Workshop Fictional participant guide Getting to the workshop The step-free entrance to the North Annex is on Cedar Lane. Bus route 8 stops on Cedar Lane. The accessible restroom is beside the lobby. The venue has no on-site car parking. Bicycle racks are in the courtyard. Follow the signs from the lobby to the participant desk. 4/4
- `workshop-guide.pdf` · p. 1 · passage 2 · cosine 0.4121
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

**Answer**

> Cedar Lane

**Source citations**

- `workshop-guide.pdf` · p. 4 · passage 5
  > Community Print Workshop Fictional participant guide Getting to the workshop The step-free entrance to the North Annex is on Cedar Lane. Bus route 8 stops on Cedar Lane. The accessible restroom is beside the lobby. The venue has no on-site car parking. Bicycle racks are in the courtyard. Follow the signs from the lobby to the participant desk. 4/4

## 5. Which room hosts the workshop, and which bus route stops on Cedar Lane?

```json
{
  "question": "Which room hosts the workshop, and which bus route stops on Cedar Lane?",
  "document_id": "8f4d9caa4d8460df516e31db6701c93952316a41c60c5990782984b8dda034aa",
  "top_k": 2
}
```

**Retrieved passages**

- `workshop-guide.pdf` · p. 4 · passage 5 · cosine 0.7608
  > Community Print Workshop Fictional participant guide Getting to the workshop The step-free entrance to the North Annex is on Cedar Lane. Bus route 8 stops on Cedar Lane. The accessible restroom is beside the lobby. The venue has no on-site car parking. Bicycle racks are in the courtyard. Follow the signs from the lobby to the participant desk. 4/4
- `workshop-guide.pdf` · p. 1 · passage 2 · cosine 0.5832
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4

**Answer**

> The workshop is hosted in Room 204, and bus route 8 stops on Cedar Lane.

**Source citations**

- `workshop-guide.pdf` · p. 1 · passage 2
  > Community Print Workshop Fictional participant guide Schedule and check-in The Community Print Workshop takes place on June 12, 2030, in Room 204 of the North Annex. Participant doors open at 09:00. Participant sign-in closes at 09:20. The safety briefing begins at 09:30 and is required before using the print tables. Show your ticket at the participant desk outside Room 204. All times use the venue’s local time. 1/4
- `workshop-guide.pdf` · p. 4 · passage 5
  > Community Print Workshop Fictional participant guide Getting to the workshop The step-free entrance to the North Annex is on Cedar Lane. Bus route 8 stops on Cedar Lane. The accessible restroom is beside the lobby. The venue has no on-site car parking. Bicycle racks are in the courtyard. Follow the signs from the lobby to the participant desk. 4/4
