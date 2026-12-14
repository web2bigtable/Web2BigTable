---
name: decompose-multi-point-numeric-synthesis
description: Orchestrating the extraction of specific numerical metrics across multiple dimensions (time, entity, or category) followed by a structured mathematical synthesis.
---

## When to Use
Apply this strategy when a request requires a final quantitative result (e.g., [Growth Rate], [Variance], [Ratio], or [Aggregation]) derived from multiple discrete data points located in different [Source_Documents], [Reporting_Periods], or [Comparative_Entities]. It is particularly effective for financial analysis, scientific trend reporting, and cross-entity benchmarking.

## Decomposition Template
1. **[Extraction_Subtasks]**: For each [Dimension_Point] (e.g., Year, Company, or Region), create a dedicated subtask to:
    - Locate the specific [Source_Document].
    - Identify the [Target_Metric] within the document.
    - Extract the [Raw_Value], [Unit], and [Contextual_Metadata] (e.g., consolidation scope, currency).
    - Provide [Evidence_Trace] (e.g., page number, direct quote, source URL).
2. **[Normalization_Step]**: (If applicable) Convert all [Extracted_Values] into a common [Standard_Unit] or [Currency] to ensure mathematical compatibility.
3. **[Synthesis_Subtask]**: Aggregate all verified [Normalized_Values] and apply the required [Mathematical_Formula] (e.g., $CAGR = (V_{final}/V_{initial})^{1/n} - 1$ or $Delta = V_A - V_B$).
4. **[Final_Formatting]**: Present the calculation steps, the source data table, and the final result with the requested [Precision/Rounding].

## Worker Assignment Rules
- **Extraction Workers**: Assign to agents with high-fidelity document retrieval and parsing capabilities. Each worker should focus on a single [Dimension_Point] to prevent cross-contamination of data.
- **Synthesis Worker**: Assign to an agent capable of symbolic math or structured data processing. This worker must receive the outputs of all Extraction Workers as dependencies.

## Verification & Anti-Patterns
- **Unit Mismatch**: Ensure workers distinguish between "Millions," "Billions," and "Absolute Units." A common failure is performing arithmetic on raw numbers with different scales.
- **Scope Inconsistency**: Verify that metrics are comparable (e.g., comparing "Consolidated Net Profit" to "Consolidated Net Profit," not "Parent Company Net Profit").
- **Temporal Alignment**: Ensure the [Time_Point] extracted matches the fiscal or calendar period requested, noting that "Year 2022" in a report might refer to a fiscal year ending in a different month.
- **Rounding Errors**: Perform intermediate calculations with maximum available precision; apply [Rounding_Rules] only to the final output.
- **Evidence Requirement**: Reject any extraction that lacks a [Source_URL] or [Quote_Location].
