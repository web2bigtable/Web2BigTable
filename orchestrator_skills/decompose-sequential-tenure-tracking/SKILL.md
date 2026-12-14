---
name: decompose-sequential-tenure-tracking
description: Partition a continuous chronological span into discrete segments to identify all entities holding a specific status, office, or record without gaps.
---

## When to Use
Use this strategy for tasks requiring a comprehensive, chronological list of [Entities] (e.g., officials, title-holders, record-breakers) who occupied a [Position] or maintained a [Status] over a long [TotalTimeRange]. This is particularly effective when the data is dense, prone to "acting" or "interim" roles, or spans multiple historical eras.

## Decomposition Template
1. **Define the Span:** Identify the absolute [StartPoint] and [EndPoint] of the [TotalTimeRange].
2. **Segment by Chronology:** Divide the [TotalTimeRange] into [N] contiguous [TimeWindows] (e.g., by decade, century, or specific historical sub-periods).
3. **Entity Extraction:** For each [TimeWindow], identify every [Entity] that held the [Position], including the exact dates of their tenure.
4. **Attribute Retrieval:** For each identified [Entity], extract required [Attributes] (e.g., birth/death dates, party affiliation, specific achievements).
5. **Boundary Reconciliation:** Compare the [EndPoint] of [TimeWindow_i] with the [StartPoint] of [TimeWindow_i+1] to ensure no [Entities] were missed during transitions.

## Worker Assignment Rules
* **Granularity:** Assign each worker a [TimeWindow] containing no more than 10–15 expected [Entities] to prevent timeouts and ensure exhaustive searching.
* **Overlap Instruction:** Instruct workers to include [Entities] whose tenure starts before the [TimeWindow] but ends within it, or starts within it and ends after it, to ensure continuity.
* **Complexity Handling:** Explicitly direct workers to look for "Acting," "Interim," or "Joint/Collective" leadership structures (e.g., committees or juntas) which are frequently omitted in high-level summaries.

## Verification & Anti-Patterns
* **The Continuity Gap:** Verify that there are no temporal gaps between the [EndYear/Date] of one row and the [StartYear/Date] of the next. If a gap exists, a worker must specifically investigate that interval.
* **The "Famous Name" Bias:** Ensure workers are not only listing well-known [Entities]. Cross-reference the total count against known historical totals for the [Position].
* **Anti-Pattern (Large Batches):** Avoid assigning a single worker a [TimeWindow] exceeding 50 years if the [Position] changes frequently; this leads to high "missing count" errors and timeouts.
* **Anti-Pattern (Attribute Confusion):** Ensure [Attributes] like "Birth Year" or "University" are tied to the [Entity] and not the [Position] to avoid data misalignment in the final merge.
