---
name: decompose-split-by-time-period
description: Apply this strategy when a query requires comparing or analyzing data across distinct time periods.
---

## When to Use
Use this decomposition strategy when the query involves temporal data that must be retrieved or analyzed for specific time windows (e.g., comparing values between years, calculating growth rates, or identifying changes over time).

## Decomposition Template
1. **Identify Time Periods**: Extract all relevant time windows (e.g., [TimeWindow_1], [TimeWindow_2], [TimeWindow_3]) from the query.
2. **Create Subtasks**: For each time window, create a subtask to retrieve or compute the relevant data (e.g., [Entity] [Category] in [TimeWindow]).
3. **Assign to Workers**: Assign each subtask to a worker for independent execution.
4. **Combine Results**: Once all subtasks are completed, combine the results to compute the final answer (e.g., calculate growth, compare values, or identify trends).

## Worker Assignment Rules
- Each time window should be assigned to a separate worker to ensure parallel execution.
- Workers should be instructed to return only the data relevant to their assigned time window.
- If a time window requires complex computation (e.g., CAGR, percentage change), ensure the worker is provided with the correct formula and data context.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Incorrect Data for Time Window**  
  - **Example**: Using wrong values for [Entity] [Category] in [TimeWindow].  
  - **Solution**: Cross-check retrieved data with authoritative sources or validate using a second worker for the same time window.

- **Anti-Pattern 2: Missing Data for Time Window**  
  - **Example**: Failing to retrieve data for [TimeWindow_2] due to external dependency or access issues.  
  - **Solution**: Implement fallback mechanisms or manual data input for missing time windows.

- **Anti-Pattern 3: Inconsistent Data Units**  
  - **Example**: Mixing units (e.g., billions vs. millions) across time windows.  
  - **Solution**: Normalize all data to a consistent unit before combining results.

- **Verification Method**: Use exact match or LLM-based judgment to compare the final answer with the expected result. Ensure all time-based subtasks are validated independently before aggregation.
