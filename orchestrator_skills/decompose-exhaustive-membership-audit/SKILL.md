---
name: decompose-exhaustive-membership-audit
description: Partition a parent entity into discrete sub-units to perform a complete census of all constituent members and their specific attributes.
---

## When to Use
Use this strategy when the objective is to generate a 100% complete list of sub-entities (e.g., administrative divisions, organizational members, or geographic components) belonging to a specific parent body. It is ideal for tasks where missing a single entry constitutes a failure and where the total population is large enough to risk timeouts if processed as a single unit.

## Decomposition Template
1. **Identify Scope:** Define the [Parent-Entity], the [Target-Member-Type], and the required [Attributes].
2. **Define Temporal Boundary:** Establish the specific [Point-In-Time] or [Time-Window] to ensure data consistency across all partitions.
3. **Partition by Sub-Unit:** Divide the [Parent-Entity] into mutually exclusive [Logical-Sub-Units] (e.g., by geography, alphabetical range, or administrative sub-category).
4. **Parallel Extraction:** For each [Logical-Sub-Unit]:
    - Enumerate every [Constituent-Member] present.
    - For each member, extract the full set of [Attributes].
5. **Consolidation:** Aggregate the results, deduplicating any members that may overlap at the boundaries of [Logical-Sub-Units].

## Worker Assignment Rules
- **Granularity:** Assign one worker per [Logical-Sub-Unit]. If a sub-unit is expected to contain more than 15-20 members with complex attributes, further subdivide the unit to prevent timeouts.
- **Context Injection:** Provide each worker with the global [Parent-Entity] context but a strictly bounded [Sub-Unit] instruction to prevent "scope creep" or redundant searching.
- **Attribute Mapping:** Ensure all workers use identical headers for [Attributes] to facilitate seamless merging.

## Verification & Anti-Patterns
- **Verification:**
    - **Sum-Check:** Compare the total count of [Constituent-Members] against a known total for the [Parent-Entity] if available.
    - **Null-Attribute Audit:** Scan for missing values in specific columns (e.g., missing "Year" or "Capacity") which often indicates a worker reached a local timeout.
    - **Boundary Check:** Verify that members at the "edges" of partitions (e.g., a team that moved regions or a district on a border) are captured exactly once.
- **Anti-Patterns:**
    - **The "Notable" Bias:** Workers extracting only famous or "top" members instead of an exhaustive list.
    - **The Timeout Cascade:** Assigning a high-density [Logical-Sub-Unit] to a single worker, leading to incomplete data or total task failure.
    - **Temporal Mixing:** Combining data from different years or versions of the [Parent-Entity] (e.g., using 2010 census data for some districts and 2020 for others).
