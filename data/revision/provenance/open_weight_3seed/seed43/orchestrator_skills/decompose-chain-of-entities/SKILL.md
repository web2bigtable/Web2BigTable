---
name: decompose-chain-of-entities
description: Apply this strategy when a task requires identifying a sequence of entities where each step depends on the result of the previous one.
---

## When to Use
Use this decomposition strategy when the task involves a sequential relationship between entities, and the final answer is derived by following a chain of dependencies or attributes from one entity to the next.

## Decomposition Template
1. **Identify the first entity** based on the initial question or input.
2. **Use the first entity to find the next entity** in the chain (e.g., via attributes, relationships, or contextual links).
3. **Repeat the process** for each subsequent entity until the final entity or attribute is reached.
4. **Combine the results** from each step to form the final answer.

## Worker Assignment Rules
- Assign one worker per entity in the chain.
- Workers should be specialized in entity identification or relationship verification.
- Ensure sequential execution: the output of one worker must be fully available before the next worker begins.
- If a worker fails or times out, reassign the task to a new worker with the same specialization.

## Verification & Anti-Patterns
- **Verification Method**: Use exact_match or llm_judge to validate the final answer and intermediate steps.
- **Anti-Patterns**:
  - Avoid assuming relationships without explicit evidence.
  - Do not skip steps in the chain, as this may lead to incorrect final answers.
  - Ensure numerical values are cross-verified if precision is critical.
  - Prevent overfitting by using generic placeholders (e.g., [Entity], [Attribute]) and avoiding task-specific knowledge.
