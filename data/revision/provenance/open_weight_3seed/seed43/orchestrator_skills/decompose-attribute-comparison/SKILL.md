---
name: decompose-attribute-comparison
description: Apply this decomposition strategy when the task involves comparing a specific attribute across two or more entities.
---

## When to Use
Use this strategy when the question requires retrieving and comparing a quantifiable or categorical attribute (e.g., financial figures, event years, academic affiliations) from multiple distinct entities (e.g., companies, individuals, regions) to determine a relative or absolute difference, or to identify a specific entity based on the comparison.

## Decomposition Template
1. **Subtask 1**: Retrieve the value of [Attribute] for [Entity_1] within [TimeWindow] or [Context].
2. **Subtask 2**: Retrieve the value of [Attribute] for [Entity_2] within [TimeWindow] or [Context].
3. **...**
4. **Subtask N**: Retrieve the value of [Attribute] for [Entity_N] within [TimeWindow] or [Context].
5. **Final Task**: Compare the retrieved values of [Attribute] across all entities and compute the [ComparisonType] (e.g., difference, maximum, minimum, match).

## Worker Assignment Rules
- Assign one worker per entity to independently retrieve the value of the specified [Attribute].
- Ensure all workers operate in parallel to avoid cascading errors.
- Use a final worker to perform the comparison and derive the final result based on the retrieved values.

## Verification & Anti-Patterns
- **Anti-Pattern 1**: Incorrect attribute value due to misinterpretation of [Context] or [TimeWindow].  
  - *Solution*: Clarify the scope and constraints of the attribute retrieval in each subtask.
- **Anti-Pattern 2**: Arithmetic or logical errors in the final comparison (e.g., incorrect subtraction, misidentifying the maximum).  
  - *Solution*: Use a dedicated worker for the comparison and explicitly verify the operation.
- **Anti-Pattern 3**: Confusing entity identifiers or misattributing values to the wrong [Entity].  
  - *Solution*: Maintain clear labeling of each [Entity] and [Attribute] in all subtasks and the final comparison.
- **Verification Method**: Use exact match or numerical tolerance (e.g., 1%) depending on the nature of [Attribute] and [ComparisonType].
