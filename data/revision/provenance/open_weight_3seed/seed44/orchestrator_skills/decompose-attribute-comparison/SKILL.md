---
name: decompose-attribute-comparison
description: Apply this decomposition strategy when the query requires comparing a specific attribute across two or more entities to satisfy a constraint.
---

## When to Use
Use this strategy when the task involves identifying or evaluating entities based on a shared attribute, such as origin, value, or classification, and requires a comparative analysis to meet a specific condition.

## Decomposition Template
1. **Entity Assignment**: Assign each [Entity] to a separate worker to extract the [Attribute] (e.g., degree institution, classification, or value).
2. **Attribute Extraction**: Each worker independently retrieves the [Attribute] for their assigned [Entity].
3. **Comparison**: Consolidate the extracted [Attribute] values and compare them to determine which [Entity] satisfies the [Constraint].

## Worker Assignment Rules
- Each [Entity] must be assigned to a distinct worker to ensure parallel and independent extraction of the [Attribute].
- Workers should be instructed to return only the [Attribute] value and any relevant metadata for comparison.
- The orchestrator is responsible for collecting and comparing the results to determine the final output.

## Verification & Anti-Patterns
- **Anti-Pattern 1**: Do not assign multiple [Entities] to a single worker if the comparison depends on distinct attribute values.
- **Anti-Pattern 2**: Avoid extracting irrelevant or redundant attributes that do not contribute to the [Constraint] evaluation.
- **Verification Method**: Use exact match or logical comparison to validate whether the final result satisfies the [Constraint] based on the extracted [Attribute] values.
