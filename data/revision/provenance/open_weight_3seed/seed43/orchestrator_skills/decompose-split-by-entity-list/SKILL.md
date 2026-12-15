---
name: decompose-split-by-entity-list
description: Apply this strategy when the task involves compiling data for a known list of [Entity]s, each requiring the extraction of specific [Attribute]s.
---

## When to Use
Use this decomposition strategy when the task is structured around a fixed list of [Entity]s, and the goal is to gather or verify [Attribute]s for each [Entity] in the list. It is particularly effective when the [Entity]s are independent and can be processed in parallel.

## Decomposition Template
1. **Identify the [Entity] list**: Determine the complete and fixed list of [Entity]s to be processed.
2. **Define the [Attribute]s to extract**: Specify the [Attribute]s required for each [Entity].
3. **Partition the [Entity] list**: Divide the [Entity] list into disjoint subsets.
4. **Assign subsets to workers**: Each worker is responsible for extracting [Attribute]s for their assigned [Entity] subset.
5. **Aggregate results**: Combine the extracted [Attribute]s from all workers into a unified dataset.

## Worker Assignment Rules
- Assign each worker a **subset of the [Entity] list** to ensure parallel processing.
- Ensure **even distribution** of [Entity]s to balance workload.
- Workers should **focus only on their assigned [Entity]s** and extract the required [Attribute]s.
- Avoid overlapping [Entity] assignments to prevent redundancy and inconsistency.

## Verification & Anti-Patterns
- **Verify row-level consistency**: Ensure that all [Entity]s are accounted for and that no [Entity] is missing or duplicated.
- **Check column accuracy**: Validate the correctness of each [Attribute] across all [Entity]s.
- **Avoid overloading workers**: Too many workers can lead to coordination overhead and timeouts; too few can cause bottlenecks.
- **Watch for low row F1 scores**: A low row F1 score may indicate missing or mismatched [Entity]s.
- **Monitor attribute-level accuracy**: If certain [Attribute]s have consistently low accuracy, consider refining the extraction instructions or retraining the workers.
