---
name: decompose-split-by-attribute-type
description: Apply this strategy when a task requires extracting multiple [Attribute]s for a single [Entity] or a small set of [Entity]s, and the attributes can be logically grouped by type.
---

## When to Use
Use this decomposition strategy when the task involves collecting multiple [Attribute]s for a small number of [Entity]s, and the attributes can be categorized into distinct types (e.g., factual, temporal, categorical). It is especially useful when full [Entity] duplication is unnecessary and parallel extraction of [Attribute] categories can reduce redundancy and improve efficiency.

## Decomposition Template
1. Identify the [Entity] set and the full list of [Attribute]s to be extracted.
2. Group [Attribute]s into distinct [Category]s based on type or domain (e.g., [Category1] = structural details, [Category2] = temporal data).
3. Assign each [Category] to a separate worker or team.
4. Ensure all workers operate on the same [Entity] set to maintain consistency and reduce duplication.
5. Aggregate results from all [Category] assignments to reconstruct the full [Entity] representation.

## Worker Assignment Rules
- Assign each worker to extract a specific [Category] of [Attribute]s.
- Ensure workers are not assigned overlapping [Category]s to avoid redundancy.
- Maintain a shared [Entity] context across all workers to ensure alignment.
- Workers should not be responsible for more than one [Category] to avoid cognitive overload and reduce error propagation.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Overlapping [Category] Assignments** – If multiple workers are assigned overlapping [Attribute] types, it may lead to inconsistent or redundant data.
- **Anti-Pattern 2: Missing [Category] Coverage** – If any [Category] is unassigned, the final [Entity] representation will be incomplete.
- **Anti-Pattern 3: Low [Column] Accuracy in Specific [Category]s** – If a [Category] has consistently low accuracy, it may indicate a need for better worker training or a more specialized decomposition.
- **Verification Tip**: Monitor [Column] accuracy per [Category] to identify underperforming areas and adjust worker assignments or training accordingly.
