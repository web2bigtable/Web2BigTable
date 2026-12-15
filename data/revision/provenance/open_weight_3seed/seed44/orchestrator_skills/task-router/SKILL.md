---
name: task-router
description: Identifies query structure and routes the orchestrator to the matching decomposition skill.
---

# Task Router Skill

This skill identifies the structure of a user query and routes it to the appropriate decomposition skill based on the induced skill clusters. The routing is determined by analyzing the query's intent, scope, and required data relationships.

## Skill Clusters and Routing Logic

### 1. **Split by Time Period (Deep Regime)**
**Use Case:** When the query involves comparing or calculating values across multiple distinct time periods.
**Example Query:** "What was the population growth rate between 2010 and 2020 for [Entity]?"
**Load skill:** `decompose-split-by-time-period`

### 2. **Chain of Entities (Deep Regime)**
**Use Case:** When the query requires a sequence of entity-based lookups, where the output of one step is the input to the next.
**Example Query:** "What is the birthplace of the person who founded [Entity] in [Year]?"
**Load skill:** `decompose-chain-of-entities`

### 3. **Attribute Comparison (Deep Regime)**
**Use Case:** When the query requires comparing a specific attribute of two or more entities.
**Example Query:** "Which university did [PersonA] and [PersonB] attend?"
**Load skill:** `decompose-attribute-comparison`

### 4. **Historical Fact Linkage (Deep Regime)**
**Use Case:** When the query requires linking a historical event or figure to a related entity or location.
**Example Query:** "Which city was the birthplace of the person who won the [Award] in [Year]?"
**Load skill:** `decompose-historical-fact-linkage`

### 5. **Split by Time Period (Wide Regime)**
**Use Case:** When the task involves collecting data across a defined chronological range.
**Example Query:** "Provide the GDP of [Country] for each year from 2000 to 2020."
**Load skill:** `decompose-split-by-time-period`

### 6. **Split by Geographic Region (Wide Regime)**
**Use Case:** When the task involves gathering data from multiple geographic regions or countries.
**Example Query:** "List the population of each state in [Country] with their capital cities."
**Load skill:** `decompose-split-by-geographic-region`

### 7. **Split by Entity List (Wide Regime)**
**Use Case:** When the task involves compiling a list of entities with associated attributes.
**Example Query:** "Provide a list of all [Entity]s in [Category] with their [Attribute]s."
**Load skill:** `decompose-split-by-entity-list`

### 8. **Split by Attribute Type (Wide Regime)**
**Use Case:** When the task involves collecting multiple attributes for a single entity or a small set of entities.
**Example Query:** "For [Entity], provide its [Attribute1], [Attribute2], and [Attribute3]."
**Load skill:** `decompose-split-by-attribute-type`

## Default Fallback

If the query does not clearly match any of the above patterns, the orchestrator should default to the most general applicable skill based on the query's structure:

- **For queries involving time-based comparisons or calculations:** Use `decompose-split-by-time-period`.
- **For queries involving sequential entity lookups:** Use `decompose-chain-of-entities`.
- **For queries involving attribute comparisons across entities:** Use `decompose-attribute-comparison`.
- **For queries involving geographic data collection:** Use `decompose-split-by-geographic-region`.
- **For queries involving entity lists with attributes:** Use `decompose-split-by-entity-list`.
- **For queries involving multiple attributes for a single entity:** Use `decompose-split-by-attribute-type`.

If the query is ambiguous and does not clearly fall into any of the above categories, the orchestrator should use `decompose-split-by-entity-list` as the final fallback.
