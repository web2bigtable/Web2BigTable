---
name: decompose-split-by-serial-number
description: Apply this decomposition strategy when the task involves compiling data for a set of [Entity]s with unique identifiers, such as serial numbers or model designations.
---

## When to Use
Use this strategy when the dataset includes [Entity]s with unique identifiers and the goal is to extract specific [Attribute]s for subsets of these [Entity]s. It is particularly effective when the identifiers can be logically grouped or partitioned (e.g., by ranges, prefixes, or categories).

## Decomposition Template
1. Identify the unique identifier field (e.g., serial number, model designation).
2. Partition the [Entity]s into non-overlapping groups or ranges of identifiers.
3. Assign each group/range to a worker for [Attribute] extraction.
4. Collect and consolidate the results from all workers into a unified dataset.

## Worker Assignment Rules
- Each worker is assigned a distinct subset of [Entity] identifiers.
- Workers extract the same set of [Attribute]s for their assigned [Entity]s.
- Ensure balanced distribution of [Entity]s across workers to avoid idle time or overload.
- Workers should be instructed to return results in a consistent format, keyed by the [Entity] identifier.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Overlapping Assignments** – Avoid assigning the same [Entity] to multiple workers to prevent redundancy and inconsistency.
- **Anti-Pattern 2: Uneven Workloads** – Ensure each worker is assigned a comparable number of [Entity]s to maintain efficiency.
- **Verification Metric**: Use row-level F1 score and column-specific accuracy to assess completeness and correctness of [Attribute] extraction.
- **Common Failure Mode**: Low row F1 and missing [Entity]s suggest incomplete coverage or poor assignment granularity.
