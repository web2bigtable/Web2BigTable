---
name: decompose-split-by-time-period
description: Apply this strategy when the main question involves comparing or analyzing a specific [Attribute] across two or more [TimeWindow]s.
---

## When to Use
Use this decomposition when the task requires evaluating a [Metric] (e.g., difference, percentage change, CAGR) that depends on data from multiple distinct [TimeWindow]s (e.g., years, quarters). The goal is to isolate and extract the [Attribute] for each [TimeWindow] separately before combining the results.

## Decomposition Template
1. **Subtask 1**: Extract [Attribute] for [TimeWindow_1] from [Entity] [Category] (e.g., annual report, financial statement).
2. **Subtask 2**: Extract [Attribute] for [TimeWindow_2] from [Entity] [Category].
3. **...** (Repeat for additional [TimeWindow]s if needed).
4. **Combine Step**: Use the extracted values to compute the [Metric] (e.g., difference, percentage change, CAGR).

## Worker Assignment Rules
- Assign each [TimeWindow] to a separate worker to ensure parallel and focused data extraction.
- Ensure all workers use the same [Attribute] definition and [Format] to maintain consistency.
- One worker may be designated to perform the final [Metric] computation after all subtask results are verified and validated.

## Verification & Anti-Patterns
- **Anti-Pattern 1**: Failing to compute the final [Metric] and only reporting intermediate values.
- **Anti-Pattern 2**: Providing incorrect or inconsistent [Attribute] values for [TimeWindow]s due to misreading or misinterpreting the source.
- **Anti-Pattern 3**: Miscalculating the [Metric] due to unit mismatch (e.g., reporting in billions instead of millions).
- **Verification Tip**: Always cross-check extracted [Attribute] values with known [Format] and expected [Trend] (e.g., growth, decline) to detect anomalies.
