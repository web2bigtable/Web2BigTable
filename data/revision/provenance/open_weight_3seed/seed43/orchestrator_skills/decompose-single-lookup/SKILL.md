---
name: decompose-single-lookup
description: Apply this strategy when the query requires a direct and unambiguous lookup of a specific fact or value, without the need for multi-step reasoning or external dependencies.
---

## When to Use
Use this decomposition strategy when the question is straightforward and can be answered by a single factual retrieval from a reliable source. It is suitable for queries that do not require inference, synthesis, or multiple data points.

## Decomposition Template
Assign the query to a single worker who is capable of directly retrieving the final answer from a relevant knowledge source. No intermediate steps or coordination between workers is required.

## Worker Assignment Rules
- Select a worker with access to the most relevant knowledge base or database for the query.
- Ensure the worker is configured to return only the exact value or fact requested.
- Avoid assigning multiple workers unless the query explicitly requires parallel validation or multi-source confirmation.

## Verification & Anti-Patterns
- **Correct Pattern**: The retrieved answer matches the expected value using exact match or semantic equivalence.
- **Anti-Pattern 1**: Over-decomposition by assigning multiple workers for a single lookup.
- **Anti-Pattern 2**: Introducing unnecessary intermediate steps or reasoning when the query is purely factual.
- **Anti-Pattern 3**: Using outdated or incorrect sources that lead to inaccurate answers.
- **Verification Method**: Use exact_match or llm_judge to validate the correctness of the retrieved answer against the expected output.
