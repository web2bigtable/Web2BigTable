---
name: decompose-split-by-organization
description: Apply this decomposition strategy when the dataset involves multiple [Organization]s and can be partitioned by entity, with each [Entity] record clearly associated with a specific [Organization].
---

## When to Use
Use this strategy when the dataset contains records that are naturally grouped by [Organization], such as [Entity]s like products, members, or models, and the goal is to extract or process these records in parallel by [Organization].

## Decomposition Template
Assign each worker a specific [Organization] to extract [Entity] records associated with that [Organization]. For example, one worker may be responsible for all [Entity] records related to [Organization] A, while another handles [Organization] B, and so on.

## Worker Assignment Rules
- Each worker is assigned a unique [Organization] from the dataset.
- Workers are responsible for extracting all [Entity] records that are associated with their assigned [Organization].
- Workers should not process [Entity] records from other [Organization]s to avoid overlap and ensure parallel efficiency.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Missing [Entity] records** – If a worker misses a significant number of [Entity] records for their assigned [Organization], it may indicate incomplete coverage or misassignment.
- **Anti-Pattern 2: Cross-[Organization] contamination** – Workers should not extract [Entity] records from other [Organization]s, as this leads to redundancy and data inconsistency.
- **Verification Metrics** – Monitor `row_f1`, `item_f1`, and column-specific accuracy to ensure that each worker is accurately extracting and labeling [Entity] records for their assigned [Organization].
- **Success Criterion** – A successful decomposition will show high `row_f1` and `item_f1` scores, with minimal missing records and high column accuracy for the assigned [Organization]s.
