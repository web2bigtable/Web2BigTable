---
name: decompose-split-by-category
description: Apply this strategy when the dataset can be naturally partitioned into distinct [Category]s, and each [Category] can be independently processed to extract [Entity] records.
---

## When to Use
Use this decomposition strategy when the dataset contains [Entity] records that are clearly grouped by [Category], and each [Category] can be assigned to a separate worker for parallel extraction. This is effective when [Entity]s are non-overlapping across [Category]s and the mapping from [Category] to [Entity] is deterministic.

## Decomposition Template
Assign each worker a specific [Category] to extract all [Entity] records that fall under that [Category]. For example, if the dataset includes [Entity]s like films or winners, and they are grouped by [Category]s like pageant names or literary source types, each worker should focus on a single [Category].

## Worker Assignment Rules
- Each worker is assigned a unique [Category].
- Workers extract only [Entity] records that belong to their assigned [Category].
- Workers should not process or extract [Entity]s from other [Category]s.
- Workers should ensure completeness and accuracy within their [Category] scope.

## Verification & Anti-Patterns
- **High missing_count** indicates incomplete coverage of [Entity]s within [Category]s.
- **Low row_f1** suggests poor alignment between predicted and gold [Entity] records, possibly due to misassignment or missed [Entity]s.
- **Low column accuracy** in key fields (e.g., [Entity] name, [TimeWindow]) indicates poor quality in the extracted data.
- **Anti-patterns to avoid**:
  - Overlapping [Category] assignments leading to redundant or conflicting [Entity] extractions.
  - Workers failing to extract all [Entity]s within their assigned [Category].
  - Workers extracting [Entity]s from unrelated [Category]s.
