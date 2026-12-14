---
name: task-router
description: Identifies query structure and routes the orchestrator to the matching decomposition skill.
---

# Task Router

This skill analyzes the structural requirements of an incoming query to determine which specialized decomposition strategy is required. It prioritizes "Deep" (multi-hop/logic-heavy) patterns before "Wide" (list/aggregation-heavy) patterns.

## Routing Logic

### 1. Deep Reasoning Patterns (Short-Answer / Multi-Step)

#### Sequential Link Traversal
*   **Structural Cue:** The query requires following a chain of relationships where the output of one step is the input for the next.
*   **Generic Example:** "Find the birth city of the architect who designed the headquarters of [Organization X]."
*   **Load skill:** `decompose-sequential-link-traversal`

#### Multi-Point Numeric Synthesis
*   **Structural Cue:** The query requires retrieving specific numbers from different points in time or different documents to perform a calculation (difference, sum, ratio).
*   **Generic Example:** "Calculate the percentage change in [Metric Y] for [Entity Z] between the Q3 report and the Q4 report."
*   **Load skill:** `decompose-multi-point-numeric-synthesis`

#### Constrained Set Logic
*   **Structural Cue:** The query requires identifying a candidate pool and applying filters, intersections, or finding an extremum (max/min) to isolate one target.
*   **Generic Example:** "Of all the [Category] items released in [Year], which one has the lowest [Attribute]?"
*   **Load skill:** `decompose-constrained-set-logic`

### 2. Wide Information Retrieval Patterns (Tables / Lists)

#### Sequential Tenure Tracking
*   **Structural Cue:** The query asks for a chronological timeline of different entities holding a single position or record over time.
*   **Generic Example:** "Provide a list of every individual who served as [Title] of [Region] between [Year A] and [Year B]."
*   **Load skill:** `decompose-sequential-tenure-tracking`

#### Periodic Event Aggregation
*   **Structural Cue:** The query requires collecting data from recurring events that happen at regular intervals (e.g., annually).
*   **Generic Example:** "List all the recipients of the [Award Name] for every year in the [Decade]s."
*   **Load skill:** `decompose-periodic-event-aggregation`

#### Exhaustive Membership Audit
*   **Structural Cue:** The query asks for a complete census of all sub-units or members belonging to a larger parent entity or geographic area.
*   **Generic Example:** "Enumerate all [Sub-Entities] currently located within the administrative boundaries of [Parent Entity]."
*   **Load skill:** `decompose-exhaustive-membership-audit`

#### Global Metric Rankings
*   **Structural Cue:** The query requires a "Top N" list based on a specific quantitative measurement across a global or broad category.
*   **Generic Example:** "Identify the [Number] largest [Entities] in the world based on their [Quantitative Metric]."
*   **Load skill:** `decompose-global-metric-rankings`

#### Constrained Entity Catalogs
*   **Structural Cue:** The query requires a comprehensive list of all products, works, or creations associated with a specific creator or source.
*   **Generic Example:** "Catalog every [Product Type] manufactured by [Company Name] that features [Specific Attribute]."
*   **Load skill:** `decompose-constrained-entity-catalogs`

## Default Fallback

If the query structure is ambiguous:
1. If the query asks for a **single specific fact** requiring multiple steps, use `decompose-sequential-link-traversal`.
2. If the query asks for a **list or table**, use `decompose-exhaustive-membership-audit`.
3. If the query involves **math**, use `decompose-multi-point-numeric-synthesis`.
