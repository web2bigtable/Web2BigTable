---
name: decompose-split-by-list-item
description: Apply this decomposition strategy when the dataset is a flat list of [Entity]s with no clear [TimeRange], [GeographicRegion], or [Category] to partition by.
---

## When to Use
Use this strategy when the input dataset consists of a list of distinct [Entity]s, and the goal is to extract full [Attribute] records for each [Entity]. This is appropriate when there is no natural grouping by [TimeRange], [GeographicRegion], or [Category], and the only logical partition is the list of [Entity]s themselves.

## Decomposition Template
Assign each worker a subset of the [Entity] list (e.g., a group of player names, ship names, or game titles) to extract full [Attribute] records for each [Entity] in their assigned group.

## Worker Assignment Rules
- Divide the [Entity] list into approximately equal-sized chunks.
- Assign each chunk to a worker.
- Ensure each worker is responsible for extracting all [Attribute]s for the [Entity]s in their assigned subset.
- Workers should not overlap in their assigned [Entity]s to avoid duplication.

## Verification & Anti-Patterns
- **Anti-pattern 1**: Assigning too many [Entity]s to a single worker can lead to timeouts or incomplete results. Monitor worker load and adjust the size of [Entity] subsets accordingly.
- **Anti-pattern 2**: Workers failing to extract all [Attribute]s for their assigned [Entity]s results in low row-level F1 and missing records. Ensure clear instructions and validation checks for completeness.
- **Anti-pattern 3**: Overlapping [Entity] assignments between workers can cause redundant work and data inconsistencies. Use strict partitioning to avoid this.
- **Verification Tip**: Use row-level F1 and item-level F1 to measure both completeness and accuracy of [Attribute] extraction per [Entity].
