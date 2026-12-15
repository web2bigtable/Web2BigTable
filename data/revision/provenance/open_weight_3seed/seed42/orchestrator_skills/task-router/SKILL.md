---
name: task-router
description: Identifies query structure and routes the orchestrator to the matching decomposition skill.
---

# Task Router Skill

This skill identifies the structure of a user query and routes it to the appropriate decomposition skill based on the induced skill clusters. The routing is determined by analyzing the query's intent, scope, and required decomposition pattern.

## Skill Clusters and Routing Logic

### 1. **Depth-Oriented Clusters (Short-Answer Patterns)**

#### **Disambiguate and Validate**
- **Use Case:** When the question involves ambiguous or overlapping entities or facts, and requires validation of multiple candidates.
- **Example Query:** "Which university in the US has the most Nobel laureates, and how many are in the field of physics?"
- **Routing Logic:** The query requires identifying and validating multiple entities (universities) and their attributes (Nobel laureates in physics).
- **Load skill:** `decompose-disambiguate-and-validate`

#### **Chain of Entities**
- **Use Case:** When the question requires a sequence of entity-based inferences, where each subtask depends on the result of the previous one.
- **Example Query:** "What is the birthplace of the author who wrote the book that was adapted into the film 'The Great Gatsby'?"
- **Routing Logic:** The query involves a logical chain of entity identification (film → book → author → birthplace).
- **Load skill:** `decompose-chain-of-entities`

#### **Split by Time Period (Deep)**
- **Use Case:** When the main question requires comparing or analyzing data across two or more distinct time periods.
- **Example Query:** "What was the percentage change in the company's profit from 2018 to 2021?"
- **Routing Logic:** The query involves extracting data for two time periods and computing a metric (percentage change).
- **Load skill:** `decompose-split-by-time-period`

---

### 2. **Breadth-Oriented Clusters (Table/List Patterns)**

#### **Split by Category**
- **Use Case:** When the dataset can be naturally divided into distinct categories, and each worker is assigned a specific category.
- **Example Query:** "List all the films adapted from literary works in the dataset."
- **Routing Logic:** The query involves grouping entities by a specific category (literary adaptations).
- **Load skill:** `decompose-split-by-category`

#### **Split by Organization**
- **Use Case:** When the dataset involves multiple organizations, and each worker is assigned a specific organization.
- **Example Query:** "Extract all the locomotive models produced by each manufacturer in the dataset."
- **Routing Logic:** The query involves partitioning the dataset by organization (manufacturer).
- **Load skill:** `decompose-split-by-organization`

#### **Split by Geographic Region**
- **Use Case:** When the dataset involves multiple geographic regions, and each worker is assigned a specific region.
- **Example Query:** "List all the events hosted in each country in the dataset."
- **Routing Logic:** The query involves partitioning the dataset by geographic region (country).
- **Load skill:** `decompose-split-by-geographic-region`

#### **Split by Time Period (Breadth)**
- **Use Case:** When the dataset spans a defined chronological range and can be partitioned by discrete time intervals.
- **Example Query:** "Extract all the operas performed between 2005 and 2007."
- **Routing Logic:** The query involves partitioning the dataset by time range (2005–2007).
- **Load skill:** `decompose-split-by-time-period`

#### **Split by List Item**
- **Use Case:** When the dataset is a flat list of entities with no clear time, geographic, or category partitioning.
- **Example Query:** "Extract full records for each player in the list."
- **Routing Logic:** The query involves assigning subsets of the entity list to workers for full record extraction.
- **Load skill:** `decompose-split-by-list-item`

---

## Default Fallback

If the query does not clearly match any of the above patterns, the orchestrator should default to the most general decomposition skill that can handle flat or unstructured data:

- **Default Skill:** `decompose-split-by-list-item`

This ensures that all queries are processed, even if the structure is not immediately clear.
