---
name: decompose-split-by-geographic-region
description: Apply this strategy when the task involves gathering [Entity] data from multiple geographic regions or countries.
---

## When to Use
Use this decomposition strategy when the scope of the task spans multiple geographic regions or countries, and the data for each region can be independently collected or extracted. It is particularly effective when the [Entity] data varies significantly by location and requires localized knowledge or sources.

## Decomposition Template
Divide the [GeographicRegion] into sub-regions or countries and assign each to a worker to extract [Entity] data with [Attribute] details.

## Worker Assignment Rules
- Assign one worker per sub-region or country to ensure focused and accurate data collection.
- Workers should be selected based on their familiarity with the assigned region or access to region-specific data sources.
- Ensure that each worker is provided with a clear scope of the [Entity] and [Attribute] to extract for their assigned region.

## Verification & Anti-Patterns
- **Low Row F1 Score**: Indicates mismatched or missing [Entity] records. Ensure all sub-regions are covered and data is consistently structured.
- **Low Column Accuracy**: Suggests inconsistencies in [Attribute] extraction. Provide standardized templates or guidelines for data formatting.
- **Missing Data**: If a significant number of [Entity] records are missing, consider increasing the number of workers or refining the decomposition granularity.
- **Timeout Events**: May occur if a region is overly complex or data sources are slow. Break down large regions into smaller sub-regions or allocate more time/resources to affected workers.
