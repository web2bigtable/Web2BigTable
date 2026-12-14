---
name: decompose-global-metric-rankings
description: Partition a global ranking task into metric-based or categorical sub-segments to ensure exhaustive identification of the top-N entities.
---

## When to Use
Use this strategy for tasks requiring a specific number of entities (e.g., Top 50, Top 100) ranked by a primary quantitative metric (e.g., [Primary-Metric]: Value, Height, Sales, Population). This is particularly effective when the global list is prone to "middle-rank" omissions or when the entities are distributed across different [Categories] or [TimeWindows].

## Decomposition Template
1. **Threshold Discovery**: Identify the approximate [Primary-Metric] value of the [Target-List-Size]-th entity to establish a global inclusion floor.
2. **Segmented Extraction**: Partition the search space into [Sub-Categories] (e.g., by region, type, or era) or [Metric-Brackets] (e.g., values between X and Y).
3. **Attribute Retrieval**: For each identified [Entity], extract required metadata and the exact [Primary-Metric] value.
4. **Global Re-Ranking**: Consolidate all extracted entities, deduplicate, and perform a final sort by [Primary-Metric] to truncate the list at [Target-List-Size].

## Worker Assignment Rules
* **Discovery Worker**: Tasked with finding the "cutoff" value to provide a baseline for other workers.
* **Segment Workers**: Each assigned a specific [Sub-Category] or [TimeWindow] to ensure no niche entities are overlooked.
* **Overlap/Buffer Workers**: In high-density metric ranges (where many entities have similar values), assign a worker to specifically audit the boundary near the [Target-List-Size] cutoff.
* **Consolidator**: A final worker or process to normalize units (e.g., converting all [Primary-Metric] values to a standard scale) and perform the final sort.

## Verification & Anti-Patterns
* **Anti-Pattern: Index-Based Partitioning**: Do not assign workers to "Entities 11-20" and "21-30" without a pre-existing, verified master list. This leads to gaps if a worker misses a single entity, shifting the entire sequence.
* **Anti-Pattern: Unit Inconsistency**: Ensure all workers use the same units for the [Primary-Metric] to prevent sorting errors during consolidation.
* **Verification**: Check the [Primary-Metric] of the last entity in the list against known entities just outside the [Target-List-Size] to ensure the "floor" was not set too high.
* **Verification**: Cross-reference entity names against [Category]-specific databases to ensure high-profile entities in specific sub-sectors were not missed.
