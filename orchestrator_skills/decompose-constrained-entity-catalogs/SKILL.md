---
name: decompose-constrained-entity-catalogs
description: Partitioning tasks that require an exhaustive inventory of items or works produced by specific entities subject to secondary filtering criteria.
---

## When to Use
Use this strategy when the objective is to generate a comprehensive catalog of [Items] (e.g., products, creative works, technical specifications) associated with a set of [Primary-Entities] (e.g., manufacturers, creators, organizations). This is particularly effective when the prompt imposes [Secondary-Constraints] such as specific timeframes, sub-categories, or geographic origins.

## Decomposition Template
1. **Entity Discovery (if needed):** If the list of [Primary-Entities] is not explicitly provided, assign a worker to identify all relevant entities that fall within the scope of the [Secondary-Constraints].
2. **Partition by Entity:** Divide the cataloging task by [Primary-Entity] or logical clusters of [Primary-Entities].
3. **Exhaustive Extraction:** For each partition, extract every [Item] that satisfies the [Secondary-Constraints], ensuring all required [Attributes] (e.g., dates, identifiers, technical specs) are captured.
4. **Global Deduplication & Synthesis:** Consolidate the partitioned lists, resolving overlaps where an [Item] might be associated with multiple [Primary-Entities].

## Worker Assignment Rules
*   **Entity-Centric Assignment:** Assign one worker per [Primary-Entity] to maintain context and ensure no items are missed within that entity's portfolio.
*   **Load Balancing:** If a single [Primary-Entity] has an exceptionally large catalog, further sub-partition by [Time-Window] or [Sub-Category] to prevent timeouts.
*   **Constraint Enforcement:** Explicitly instruct workers to filter out [Items] that do not meet the [Secondary-Constraints] to prevent over-generation.

## Verification & Anti-Patterns
*   **Anti-Pattern: Fragmented Search:** Avoid splitting a single entity's catalog across too many workers, as this leads to inconsistent attribute formatting and missing items.
*   **Anti-Pattern: Shallow Retrieval:** Ensure workers do not stop after finding a "representative sample"; the task requires a comprehensive catalog.
*   **Verification Step:** Cross-check the extracted [Item] counts against known totals for the [Primary-Entity] where possible.
*   **Attribute Consistency:** Verify that [Attributes] like dates, measurements, or classifications follow a uniform schema across all worker outputs.
