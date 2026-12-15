---
name: decompose-disambiguate-and-validate
description: Apply this strategy when a question involves ambiguous or overlapping [Entities] or [Facts], requiring disambiguation and validation of multiple candidates.
---

## When to Use
Use this decomposition strategy when the question involves identifying or validating a specific [Entity] among multiple plausible candidates, or when [Facts] are conflicting, incomplete, or require contextual resolution. This is common in historical, cultural, or identity-based queries where multiple interpretations or sources exist.

## Decomposition Template
1. **List Potential [Entity] Candidates**: Identify all plausible [Entities] that could satisfy the question based on available information or initial search results.
2. **Validate Against [Constraints] or [Attributes]**: For each candidate, cross-check with known [Constraints] (e.g., time, location, role) or [Attributes] (e.g., profession, relationships, events) to assess plausibility.
3. **Resolve Conflicts or Ambiguities**: Compare and contrast conflicting or overlapping information between candidates. Use contextual clues, temporal alignment, or source credibility to determine the most accurate [Entity].
4. **Extract Final [Fact]**: Once the correct [Entity] is identified, extract the relevant [Fact] or [Attribute] that directly answers the question.

## Worker Assignment Rules
- Assign **at least 3 workers** to independently identify and validate [Entity] candidates.
- Workers should be instructed to **flag contradictions** and **provide source-based justifications** for their selections.
- Use a **consensus or adjudication step** to resolve discrepancies between worker outputs, prioritizing candidates with the most consistent and well-supported [Attributes].

## Verification & Anti-Patterns
- **Anti-Pattern 1**: Accepting the first plausible [Entity] without validating against all [Constraints].  
  ✅ *Fix*: Always validate all candidates against the full set of [Constraints] or [Attributes].
- **Anti-Pattern 2**: Overlooking conflicting [Facts] between worker results.  
  ✅ *Fix*: Explicitly compare and resolve contradictions in the final synthesis step.
- **Anti-Pattern 3**: Assuming [Entity] identity without sufficient contextual evidence.  
  ✅ *Fix*: Require at least two independent sources or attributes to confirm [Entity] identity.
- **Verification Method**: Use a [LLM Judge] or [Human Judge] to evaluate the final [Fact] against the standard answer, ensuring alignment with historical, factual, or contextual accuracy.
