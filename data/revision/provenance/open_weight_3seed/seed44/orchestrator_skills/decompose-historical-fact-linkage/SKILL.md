---
name: decompose-historical-fact-linkage
description: Apply this strategy when a query requires connecting a historical entity to a related event, figure, or attribute through contextual or temporal relationships.
---

## When to Use
Use this decomposition strategy when the query involves identifying a historical entity and its associated event or figure, and then tracing a contextual or temporal relationship to extract a specific attribute or related entity.

## Decomposition Template
1. **Identify the [Entity]**: Determine the primary subject or object in the historical context (e.g., a person, institution, or event).
2. **Determine the [HistoricalEvent]**: Locate the key historical event or milestone associated with the entity.
3. **Trace the [Relationship]**: Establish the contextual or temporal link between the entity and the event (e.g., "founded by", "occurred in", "related to").
4. **Extract the [Attribute]**: Identify the final piece of information or related entity derived from the relationship (e.g., a year, location, or title).

## Worker Assignment Rules
- Assign one worker to identify the [Entity] and [HistoricalEvent].
- Assign a second worker to trace the [Relationship] and extract the [Attribute].
- Ensure workers operate independently to avoid bias and confirm consistency in the final output.

## Verification & Anti-Patterns
- **Verification Method**: Use exact match or semantic similarity to validate the final extracted [Attribute] against a trusted source.
- **Anti-Patterns**:
  - Avoid assuming relationships without explicit historical evidence.
  - Do not conflate similar-sounding names or events without contextual disambiguation.
  - Refrain from using modern knowledge or assumptions to fill in historical gaps.
