---
name: decompose-split-by-geographic-region
description: Apply this strategy when the dataset involves multiple geographic regions and the task can be independently executed per region.
---

## When to Use
Use this decomposition strategy when the dataset contains records associated with distinct geographic regions (e.g., countries, states, cities) and the task involves extracting or processing data specific to each region. It is particularly effective when the data is naturally partitionable by location and regional boundaries are well-defined.

## Decomposition Template
Assign each worker a specific [GeographicRegion] to extract [Entity] records (e.g., events, districts) hosted or located in that region. Workers should focus only on the subset of data relevant to their assigned region to ensure parallel and independent processing.

## Worker Assignment Rules
- Each worker is assigned a unique [GeographicRegion].
- Workers must extract only [Entity] records that fall within the boundaries of their assigned region.
- Workers should not process or report on data outside their assigned [GeographicRegion].
- If a record spans multiple regions, it should be assigned to the worker responsible for the primary or most relevant region.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Overlap in Region Assignments** – Avoid assigning overlapping or ambiguous regions to multiple workers to prevent redundant or conflicting work.
- **Anti-Pattern 2: Missing Regional Coverage** – Ensure all relevant [GeographicRegion]s are covered by at least one worker to avoid missing data.
- **Verification Metric: Row F1 Score** – A low row F1 score may indicate missed or misassigned [Entity] records within a region.
- **Verification Metric: Column Accuracy** – Monitor accuracy per column to detect inconsistencies in data extraction within a region.
- **Error Handling: Missing Count** – A high number of missing records may suggest incomplete coverage or misassignment of regions.
