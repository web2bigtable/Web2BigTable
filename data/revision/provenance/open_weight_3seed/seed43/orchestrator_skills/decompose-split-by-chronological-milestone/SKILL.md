---
name: decompose-split-by-chronological-milestone
description: Apply this decomposition strategy when the task involves tracking [Event]s or [Entity]s that mark significant milestones over time.
---

## When to Use
Use this strategy when the task requires identifying and extracting [Event]s or [Entity]s that achieved a [Milestone] within specific [TimeRange]s or [Year]s. It is particularly effective for tasks with a clear temporal progression and distinct phases or stages.

## Decomposition Template
Assign workers to extract [Event]s or [Entity]s that achieved [Milestone] in specific [TimeRange]s or [Year]s. Each worker should focus on a distinct [TimeWindow] to ensure parallel progress and reduce overlap.

## Worker Assignment Rules
- Divide the full timeline into non-overlapping [TimeWindow] intervals.
- Assign each [TimeWindow] to a worker.
- Workers should extract all [Event]s or [Entity]s that achieved the [Milestone] within their assigned [TimeWindow].
- Ensure each [TimeWindow] is of sufficient size to yield meaningful data but small enough to be manageable.

## Verification & Anti-Patterns
- **Anti-Pattern 1:** Overlapping [TimeWindow] assignments can lead to redundant or conflicting data.
- **Anti-Pattern 2:** Failing to define clear [Milestone] criteria may result in inconsistent or incomplete extractions.
- **Verification Tip:** Compare the number of [Event]s or [Entity]s extracted per [TimeWindow] to ensure coverage and completeness.
- **Verification Tip:** Use [Hop_1] and [Hop_2] cross-checks to validate consistency across adjacent [TimeWindow] intervals.
