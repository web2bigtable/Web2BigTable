---
name: task-router
description: Identifies query structure and routes the orchestrator to the matching decomposition skill.
---

# Task Router Skill

This skill identifies the structure of a user query and routes it to the appropriate `decompose-<type_name>` skill for further processing. The routing is based on the query's intent, whether it involves collecting data across time, entities, regions, or attributes, or requires a deep comparison or lookup.

## Skill Clusters

### 1. **Split by Time Period (Deep)**
**Use case:** When the query asks for a comparison or aggregation of data across specific time points or ranges.
**Example:** "How many awards did the company win in 2018 compared to 2021?"

**Load skill:** `decompose-split-by-time-period`

---

### 2. **Chain of Entities (Deep)**
**Use case:** When the query requires a sequence of entity lookups, where each step depends on the result of the previous one.
**Example:** "Who directed the film that won the best picture award in 2020?"

**Load skill:** `decompose-chain-of-entities`

---

### 3. **Attribute Comparison (Deep)**
**Use case:** When the query asks to compare a specific attribute (e.g., revenue, number of employees) between two or more entities.
**Example:** "Which university has a higher ranking, Stanford or MIT?"

**Load skill:** `decompose-attribute-comparison`

---

### 4. **Single Lookup (Deep)**
**Use case:** When the query is a direct question that can be answered with a single fact or value.
**Example:** "What is the capital of France?"

**Load skill:** `decompose-single-lookup`

---

### 5. **Split by Entity List (Wide)**
**Use case:** When the query involves compiling data for a known list of entities.
**Example:** "List the population of each city in the list: [CityA, CityB, CityC]."

**Load skill:** `decompose-split-by-entity-list`

---

### 6. **Split by Geographic Region (Wide)**
**Use case:** When the query involves gathering data for entities distributed across geographic regions.
**Example:** "Provide the GDP of each country in the European Union."

**Load skill:** `decompose-split-by-geographic-region`

---

### 7. **Split by Attribute Type (Wide)**
**Use case:** When the query involves collecting multiple attributes for a set of entities.
**Example:** "For each car model, provide the price, year, and manufacturer."

**Load skill:** `decompose-split-by-attribute-type`

---

### 8. **Split by Structured Event (Wide)**
**Use case:** When the query involves compiling data for a series of events with known constraints.
**Example:** "List all sports events held in 2022 with a prize pool over $1 million."

**Load skill:** `decompose-split-by-structured-event`

---

### 9. **Split by Chronological Tenure (Wide)**
**Use case:** When the query involves documenting the tenures of entities (e.g., officials) over time.
**Example:** "Who were the mayors of CityX during the years 2010–2015?"

**Load skill:** `decompose-split-by-chronological-tenure`

---

### 10. **Split by Serial Number (Wide)**
**Use case:** When the query involves compiling data for entities with unique identifiers.
**Example:** "Provide the production year and model for each car with serial numbers from 1000 to 1010."

**Load skill:** `decompose-split-by-serial-number`

---

### 11. **Split by Chronological Milestone (Wide)**
**Use case:** When the query involves tracking events or entities that mark significant milestones over time.
**Example:** "List all major scientific discoveries made in the 1990s."

**Load skill:** `decompose-split-by-chronological-milestone`

---

## Default Fallback

If the query does not clearly match any of the above patterns, the orchestrator should default to the `decompose-split-by-time-period` skill for time-based queries, or `decompose-split-by-entity-list` for list-based queries. For all other ambiguous or novel query types, use the `decompose-split-by-attribute-type` skill as a general fallback for structured data collection.
