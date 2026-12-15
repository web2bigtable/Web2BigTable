---
name: decompose-split-by-time-period
description: Apply this strategy when a query requires comparing or calculating values across two or more distinct time periods.
---

## When to Use
Use this decomposition strategy when the query involves comparing [Attribute] values across different [TimePeriod]s, such as calculating differences, growth rates, or changes over time.

## Decomposition Template
1. Identify the [Attribute] to be measured and the [TimePeriod]s involved.
2. Assign each [TimePeriod] to a separate worker to extract the [Attribute] value.
3. Combine the extracted values to perform the [Operation] (e.g., subtraction, percentage change, average growth rate).

## Worker Assignment Rules
- Each [TimePeriod] should be assigned to a dedicated worker to ensure parallel and focused data extraction.
- Workers should be instructed to extract only the [Attribute] relevant to their assigned [TimePeriod].
- A final aggregator worker (optional) may be used to perform the [Operation] and produce the final result.

## Verification & Anti-Patterns
- **Correct Pattern**: All [TimePeriod] values are accurately extracted and the [Operation] is correctly applied.
- **Anti-Pattern 1**: Inconsistent or incorrect [Attribute] values for [TimePeriod]s due to misinterpretation or data source errors.
- **Anti-Pattern 2**: Failing to extract data for all required [TimePeriod]s, leading to incomplete or missing inputs for the [Operation].
- **Anti-Pattern 3**: Incorrect [Operation] logic (e.g., using absolute difference instead of percentage change when required).
- Always verify the final [Operation] result against expected ranges or known benchmarks to detect anomalies.
