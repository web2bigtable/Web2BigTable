---
name: decompose-split-by-structured-event
description: Apply this strategy when the task involves compiling structured data for a series of [Event]s under shared [Constraint]s, and the data can be categorized by [Event] types or [Category]s.
---

## When to Use
Use this decomposition strategy when the task requires extracting structured information about multiple [Event]s, each of which falls into a predefined [Category] or [Type], and all must adhere to a common [Constraint] (e.g., time period, format, or data schema).

## Decomposition Template
Assign a group of workers to extract data for each [Event] [Type] or [Category] independently, ensuring all outputs conform to the shared [Constraint]. Workers should focus on a subset of [Event]s defined by their [Category], and extract relevant [Attribute]s (e.g., [ModelDesignation], [PowerOutput], [Dates]).

## Worker Assignment Rules
- Each worker is assigned a specific [Category] or [Type] of [Event] to process.
- Workers must extract data for all [Event]s in their assigned [Category] under the shared [Constraint].
- Workers should be instructed to focus on specific [Attribute]s relevant to their [Category] and to follow a consistent [Format] for output.
- Avoid overlapping assignments to prevent redundancy and ensure complete coverage of [Event] types.

## Verification & Anti-Patterns
- **Anti-Pattern 1: Missing [Event]s** – Ensure all [Event]s in the [Category] are processed. Low `row_f1` and high `missing_count` indicate incomplete coverage.
- **Anti-Pattern 2: Inconsistent [Attribute] Extraction** – Monitor `column_accuracy` for each [Attribute]. Low accuracy suggests workers are not consistently extracting or formatting data.
- **Anti-Pattern 3: Overlap in [Category] Assignments** – Avoid assigning the same [Event] [Type] to multiple workers to prevent duplication and confusion.
- **Verification Tip** – Use `item_f1` to evaluate the overall quality of extracted [Event] data, and compare `gold_rows` with `pred_rows` to assess completeness.
