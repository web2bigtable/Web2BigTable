---
name: decompose-split-by-geographic-region
description: Apply this strategy when the task involves gathering data for entities distributed across geographic regions, and regional specialization can improve data extraction accuracy.
---

## When to Use
Use this decomposition strategy when the task requires collecting or extracting data for [Entity]s that are spread across [GeographicRegion]s, and the data varies significantly by region. It is particularly effective when regional knowledge or localized data sources are necessary for accurate extraction of [Attribute]s.

## Decomposition Template
1. Identify the full scope of [GeographicRegion]s relevant to the task.
2. Divide the [GeographicRegion] into manageable subregions (e.g., by country, city, or administrative boundaries).
3. Assign each subregion to a dedicated worker.
4. Instruct each worker to extract [Entity] data and [Attribute]s specific to their assigned subregion.
5. Aggregate the results from all workers to form the complete dataset.

## Worker Assignment Rules
- Assign workers to subregions based on their familiarity with the area or access to localized data sources.
- Ensure each worker is responsible for a distinct and non-overlapping subregion to avoid duplication.
- Provide clear instructions on the [Entity]s and [Attribute]s to extract within the assigned geographic scope.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Overlapping Assignments** – Avoid assigning the same [GeographicRegion] to multiple workers, which can lead to redundant or conflicting data.
- **Anti-Pattern 2: Missing Subregions** – Ensure all relevant [GeographicRegion]s are covered to prevent data gaps.
- **Verification Metric**: Monitor row-level F1 score and column accuracy for [Attribute]s like [Event Category], [Host City], and [Country/Territory] to detect underperformance in specific regions.
- **Low Accuracy Indicators**: If [Official Event Name] or [Main Venue] have low column accuracy, consider reassigning or providing additional guidance to workers in those regions.
