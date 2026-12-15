---
name: decompose-chain-of-entities
description: Apply this strategy when a question requires sequential inferences between entities, attributes, or relationships.
---

## When to Use
Use this decomposition strategy when the question involves a logical sequence of entity-based inferences, where each step depends on resolving the previous one. This is common in multi-hop reasoning tasks that require identifying entities, extracting attributes, and resolving relationships in a chain.

## Decomposition Template
1. **Identify the first [Entity]** mentioned in the question.
2. **Extract a key [Attribute] or [Relationship]** associated with that [Entity].
3. **Use the extracted [Attribute] or [Relationship]** to identify the next [Entity] in the chain.
4. **Repeat the process** until the final [Attribute] or [Fact] is resolved.
5. **Synthesize the chain of inferences** to provide the final answer.

## Worker Assignment Rules
- Assign one worker per [Entity] or [Hop] in the chain.
- Workers should be specialized in [Entity] identification, [Attribute] extraction, and [Relationship] resolution.
- Ensure sequential handoff of results from one worker to the next.
- Use a timeout mechanism to prevent bottlenecks at any [Hop].

## Verification & Anti-Patterns
- **Verification Method**: Use exact_match or llm_judge to validate the final answer against the ground truth.
- **Anti-Patterns**:
  - Avoid jumping multiple [Hops] at once without resolving intermediate [Entities] or [Attributes].
  - Do not assume relationships without explicit evidence from the source data.
  - Prevent overfitting by using only generic placeholders (e.g., [Entity], [Attribute], [Relationship]) and avoiding task-specific details.
