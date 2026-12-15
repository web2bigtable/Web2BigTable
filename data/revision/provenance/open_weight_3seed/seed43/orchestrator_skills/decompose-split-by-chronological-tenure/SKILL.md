---
name: decompose-split-by-chronological-tenure
description: Apply this strategy when the task involves documenting the chronological tenures of [Entity]s over a [TimeRange], requiring extraction of [Entity]s who held [Role] during specific time segments.
---

## When to Use
Use this decomposition strategy when the task involves tracking [Entity]s (e.g., officials, leaders) who held [Role]s over a continuous or segmented [TimeRange], and the goal is to extract accurate and complete tenure records.

## Decomposition Template
Divide the [TimeRange] into non-overlapping [TimeWindow]s and assign each [TimeWindow] to a worker to extract [Entity]s who held [Role] during that period.

## Worker Assignment Rules
- Each worker is assigned a distinct [TimeWindow] within the overall [TimeRange].
- Workers should extract all [Entity]s who held [Role] during their assigned [TimeWindow].
- Workers must document [Entity] attributes such as [Administrator Name], [Official Title], [Start Year], [End Year], and any relevant contextual [Category]s (e.g., [Capital City], [Reigning Monarch]).

## Verification & Anti-Patterns
- **Anti-Pattern 1:** Overlapping [TimeWindow] assignments can lead to redundant or conflicting data.
- **Anti-Pattern 2:** Failing to cover the full [TimeRange] results in missing [Entity] records.
- **Verification Rule:** Ensure that the union of all worker outputs spans the full [TimeRange] and that [Entity]s are correctly attributed to their [Role]s and [TimeWindow]s.
- **Expected Outcome:** High [row_f1] and [column_accuracy] across all [Entity] attributes, with minimal [missing_count].
