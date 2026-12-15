---
name: decompose-split-by-attribute-type
description: Apply this strategy when the task involves collecting multiple [Attribute]s for a set of [Entity]s and workers can be specialized by [Attribute] type.
---

## When to Use
Use this decomposition strategy when the task requires extracting multiple distinct [Attribute]s for a collection of [Entity]s, and it is feasible to assign workers to focus on specific [Attribute] categories across all [Entity]s.

## Decomposition Template
Assign each worker to extract a specific [Attribute] type (e.g., [Value], [Owner], [Year]) for all [Entity]s in the dataset. This ensures focused attention on [Attribute] categories and can improve consistency and accuracy for each type.

## Worker Assignment Rules
- Divide the set of [Attribute]s into distinct categories.
- Assign each worker to extract values for one [Attribute] category across all [Entity]s.
- Ensure that all [Attribute] categories are covered by at least one worker.
- Avoid overlapping assignments to prevent redundancy and confusion.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Low accuracy in specific [Attribute] columns**  
  If certain [Attribute] types show significantly lower accuracy (e.g., < 10%), consider retraining or reassigning workers for those categories.
- **Anti-Pattern 2: Missing [Entity] rows**  
  If many [Entity] rows are missing from the final output, ensure that workers are instructed to extract [Attribute]s for all [Entity]s, not just a subset.
- **Anti-Pattern 3: Inconsistent [Entity] matching**  
  If row-level F1 is low, improve [Entity] identification and matching logic to ensure alignment between predicted and gold-standard rows.
- **Verification Tip:** Monitor column-level accuracy to identify underperforming [Attribute] types and adjust the decomposition or training accordingly.
