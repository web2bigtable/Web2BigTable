---
name: decompose-chain-of-entities
description: Apply this strategy when a query requires sequential entity identification and attribute retrieval, where each step depends on the output of the previous one.
---

## When to Use
Use this decomposition strategy when the query involves a **chain of dependencies** between entities, where resolving one entity or attribute is necessary to proceed to the next. This is common in multi-hop factual reasoning tasks.

## Decomposition Template
1. **Identify the first [Entity] and its [Attribute]** based on the initial input or context.
2. **Use the retrieved [Attribute] as input to identify the next [Entity]** in the chain.
3. **Repeat the process** until the final [Attribute] is retrieved.
4. **Aggregate the results** from each step to form the final answer.

## Worker Assignment Rules
- Assign **specialized workers** to each step in the chain to ensure focused reasoning and reduce error propagation.
- Use **sequential handoff** between workers: the output of one worker becomes the input of the next.
- If a worker fails to resolve an entity or attribute, **reassign the step** to a different worker or escalate for clarification.
- Ensure **timeouts are handled gracefully** by allowing fallback or reassignment without breaking the chain.

## Verification & Anti-Patterns
- **Verify each step independently** to catch early errors before they propagate.
- **Avoid hardcoding entity names or attributes**; use dynamic retrieval based on context.
- **Watch for mismatched entity types** (e.g., confusing a person with an organization).
- **Reject answers with inconsistent or conflicting attributes** across steps.
- **Use exact match or semantic validation** depending on the task to ensure correctness.
- **Do not assume relationships** not explicitly supported by the data or context.
