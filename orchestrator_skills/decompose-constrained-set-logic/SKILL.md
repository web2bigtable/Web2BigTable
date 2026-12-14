---
name: decompose-constrained-set-logic
description: Orchestrates the isolation of a specific entity by generating candidate sets and applying intersection, filtering, or extremum logic based on multi-layered constraints.
---

## When to Use
Apply this strategy when a query requires identifying a specific [Target_Entity] that must satisfy multiple independent conditions, belong to the intersection of two or more [Sets], or represent a unique [Extremum] (e.g., the oldest, the most frequent, the only one with a specific property) within a defined group.

## Decomposition Template
1.  **Set Generation**: Identify and list all members of [Set_A] based on [Primary_Criteria] and [Set_B] based on [Secondary_Criteria].
2.  **Constraint Application**: 
    *   If the logic is **Intersection**: Compare [Set_A] and [Set_B] to find common [Entities].
    *   If the logic is **Filtering**: Apply [Constraint_X] (e.g., geographic, temporal, or categorical) to prune [Set_A].
    *   If the logic is **Extremum**: Rank the members of the filtered set by [Property_P] to identify the [Maximum/Minimum/Unique] member.
3.  **Entity Isolation**: Confirm the [Target_Entity] is the only one satisfying all combined logical predicates.
4.  **Attribute Retrieval**: Extract the specific [Target_Value] or [Supporting_Evidence] associated with the isolated [Target_Entity].

## Worker Assignment Rules
*   **Worker 1 (Researcher)**: Responsible for exhaustive retrieval of [Set_A] and [Set_B]. Must provide verifiable lists with source citations for each member.
*   **Worker 2 (Logic/Analyst)**: Performs the set operations (Intersection/Filter/Rank). Must explicitly state why entities were excluded and how the [Target_Entity] was isolated.
*   **Worker 3 (Verifier)**: Cross-references the [Target_Entity] against the original constraints to ensure no "false positives" or "off-by-one" errors (especially in extremum selection).

## Verification & Anti-Patterns
*   **Exhaustiveness Check**: Ensure [Set_A] was fully populated before filtering. Missing a candidate at the start leads to an incorrect "unique" selection.
*   **Constraint Order**: Apply broad filters before specific extremum calculations to reduce computational/search noise.
*   **Anti-Pattern (Attribute Drift)**: Ensure the final [Target_Value] retrieved in the last step belongs to the [Target_Entity] identified in the logic step, not a different member of the initial set.
*   **Anti-Pattern (Tie-Breaking)**: If an [Extremum] search yields multiple entities (a tie), the orchestrator must trigger a sub-step to find a tie-breaking constraint or report all qualifying entities.
