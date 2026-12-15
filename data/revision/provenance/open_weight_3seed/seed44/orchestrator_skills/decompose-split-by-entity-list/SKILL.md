---
name: decompose-split-by-entity-list
description: Apply this strategy when the task involves compiling a list of [Entity]s with associated [Attribute]s, and the [Entity] list is large enough to benefit from parallel processing.
---

## When to Use
Use this decomposition strategy when the primary goal is to extract structured data (e.g., [Attribute]s) for a list of [Entity]s, and the [Entity] list can be logically partitioned into non-overlapping subsets. It is particularly effective when the [Entity]s are independent and the [Attribute]s are consistent across all [Entity]s.

## Decomposition Template
1. **Identify the [Entity] list** to be processed.
2. **Divide the [Entity] list into chunks** of manageable size, ensuring balanced distribution.
3. **Assign each chunk to a worker**, instructing them to extract the required [Attribute]s and [Constraint]s for each [Entity] in their subset.
4. **Aggregate the results** from all workers into a unified output.

## Worker Assignment Rules
- Each worker should be assigned a **distinct and non-overlapping subset** of the [Entity] list.
- Workers should be instructed to **extract the same set of [Attribute]s** for each [Entity] in their subset.
- Workers should **avoid introducing new [Entity]s** not in their assigned list.
- Workers should **flag missing or ambiguous [Attribute]s** for later review.

## Verification & Anti-Patterns
- **High missing_count** indicates incomplete [Entity] processing or poor [Attribute] extraction.
- **Low row_f1** suggests misalignment between [Entity]s in the output and the expected [Entity] list.
- **Low column_accuracy** for specific [Attribute]s indicates potential ambiguity or inconsistency in the data source.
- **Avoid overloading workers** with too many [Entity]s per assignment, which can reduce accuracy.
- **Avoid assigning overlapping [Entity]s** to multiple workers, which can lead to duplication and inconsistency.
