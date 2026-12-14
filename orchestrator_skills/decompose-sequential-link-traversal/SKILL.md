---
name: decompose-sequential-link-traversal
description: Decomposes complex multi-hop queries into a linear chain of entity-attribute mappings where each result serves as the pivot for the next search.
---

## When to Use
Use this strategy when a query cannot be answered directly but requires navigating a series of relational links (e.g., "Find the [Attribute] of the [Relative] of the [Creator] of [Entity]"). It is ideal for "hidden" targets where the final subject is only identifiable after resolving one or more intermediate dependencies.

## Decomposition Template
1.  **Identify Starting Node:** Extract the [Initial_Entity] and the first [Relational_Link] from the prompt.
2.  **Hop 1 (Pivot Discovery):** Search for [Initial_Entity] to retrieve [Attribute_1]. Define [Attribute_1] as [Pivot_Entity_A].
3.  **Hop 2 (Intermediate Link):** Search for [Pivot_Entity_A] to retrieve [Attribute_2]. Define [Attribute_2] as [Pivot_Entity_B].
4.  **Hop N (Final Target):** Repeat the sequence until the [Final_Target_Attribute] is reached.
5.  **Synthesis:** Aggregate the chain of evidence to confirm the path from [Initial_Entity] to the final answer.

## Worker Assignment Rules
*   **Sequential Dependency:** Assign workers to specific "hops." Worker N must receive the verified output of Worker N-1 to ensure the search pivot is accurate.
*   **Evidence Requirement:** Each worker must provide explicit proof of the relationship (e.g., "Entity X is the [Role] of Entity Y") and cite sources for the specific attribute retrieved.
*   **Disambiguation:** If a hop results in multiple potential entities (e.g., two people with the same name), the worker must use secondary constraints from the original prompt to filter the correct pivot.

## Verification & Anti-Patterns
*   **Link Integrity:** Verify that the [Attribute] identified in Step N is truly the [Subject] used in Step N+1. A common failure is "semantic drifting" where the worker switches to a similar but incorrect entity.
*   **Temporal Consistency:** Ensure that attributes like "current record holder" or "latest award" are verified against the [TimeWindow] specified in the prompt.
*   **Anti-Pattern (The Shortcut):** Avoid jumping directly to a suspected final answer without documenting the intermediate links. This prevents "hallucinated associations" where the model assumes a relationship that does not exist.
*   **Anti-Pattern (Broken Chain):** If a link in the sequence is null or unverified, the entire decomposition must halt or branch to find an alternative path rather than guessing the next pivot.
