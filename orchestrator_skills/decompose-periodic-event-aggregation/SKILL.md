---
name: decompose-periodic-event-aggregation
description: Partition tasks by discrete time intervals and sub-categories to aggregate recurring event data, nominees, or specific occurrences across a multi-year or multi-season span.
---

## When to Use
Use this strategy when a request requires a comprehensive list or table of data points that repeat on a regular schedule (e.g., annual awards, seasonal sports drafts, periodic conferences, or recurring pageants). It is particularly effective when the target data involves multiple [Attributes] per [Event] and spans a significant [TimeRange].

## Decomposition Template
1.  **Identify Temporal Bounds:** Define the start and end of the [TimeRange] and the specific [TimeUnit] (e.g., Year, Season, Fiscal Quarter).
2.  **Partition by [TimeUnit]:** Create sub-tasks where each worker is responsible for a specific, non-overlapping [TimeUnit].
3.  **Define [Entity] Scope:** Specify the [EventSeries] or [Category] to be searched within each [TimeUnit] (e.g., "All nominees for [Category] in [Year]").
4.  **Map [Attribute] Extraction:** List the specific columns or data points required for each [Entity] (e.g., [Name], [Location], [Result], [SecondaryDetail]).
5.  **Consolidation:** Aggregate the discrete [TimeUnit] outputs into a chronological or categorized master list.

## Worker Assignment Rules
*   **Granularity:** Assign one worker per [TimeUnit] if the density of [Entities] is high (e.g., 50+ entries per year). If density is low, cluster 3–5 [TimeUnits] per worker.
*   **Context Isolation:** Ensure workers are instructed to search only within their assigned [TimeWindow] to prevent duplicate entries or temporal drift.
*   **Attribute Focus:** If specific [Attributes] are historically difficult to extract (e.g., "Venue" or "Format"), provide explicit definitions or secondary search steps for those fields.

## Verification & Anti-Patterns
*   **Verification:** 
    *   Check for "Temporal Gaps": Ensure every [TimeUnit] in the requested range is represented in the final output.
    *   Cross-Reference Counts: If an [EventSeries] typically has a fixed number of occurrences (e.g., 10 nominees per year), verify that the count matches the expected frequency.
    *   Key Consistency: Validate that [Entity] names are consistent with the specific [TimeUnit] (e.g., no 2022 winners appearing in 2021 data).
*   **Anti-Patterns:**
    *   **The "Over-Batching" Trap:** Assigning too many [TimeUnits] to a single worker, leading to truncated results or "missingness" in the middle of the range.
    *   **Attribute Hallucination:** Workers filling in [SecondaryDetails] from a different year because the current year's data was harder to find.
    *   **Header Mismatch:** Using inconsistent naming conventions for [Attributes] across different workers, complicating the final merge.
