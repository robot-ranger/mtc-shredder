---
name: mtconnect-doc-lookup
description: 'Look up MTConnect concepts, structure, and constraints from model.mtconnect.org and the normative SysML model XML (v2.8). Use for schema mapping, element/attribute discovery, and requirement cross-checks.'
argument-hint: 'What MTConnect concept, element, or constraint should be looked up?'
---

# MTConnect Documentation Lookup

Use this skill to find authoritative MTConnect model details from:
- Public model browser at https://model.mtconnect.org
- Normative model XML: ./references/MTConnectSysMLModel_V2.8.xml

## When to Use
- You need the canonical meaning of an MTConnect class, type, relationship, or attribute.
- You are mapping API payload fields to MTConnect model entities.
- You must verify whether a field or constraint is normative versus inferred.
- You need citations for implementation decisions in code review or docs.

## Inputs
- User question or target concept (for example: Device, Component, DataItem, Composition, Condition, Observation subtype, relationship cardinality, allowed values).
- Optional version hint (default is v2.8 normative model).

## Procedure
1. Normalize the request.
- Extract exact candidate terms and aliases (singular/plural, camel case, snake case).
- Separate concept lookup from constraint lookup.

2. Start with the public model browser.
- Navigate to model.mtconnect.org for quick semantic orientation and terminology.
- Capture entity names, hierarchy, and linked model concepts.

3. Validate in normative XML.
- Use the v2.8 XML model as source of truth for machine-readable structure.
- Locate exact class/type/attribute names and inspect containing package/context.
- Confirm relationship direction, multiplicity/cardinality, and constraints where present.

4. Reconcile naming gaps.
- If browser labels differ from XML names, map friendly label to normative symbol.
- If multiple plausible matches exist, keep all candidates and rank by confidence.

5. Produce a grounded answer.
- Return: exact model term, concise definition, structural context, and constraints.
- Distinguish clearly:
  - Normative (explicit in XML)
  - Informative (browser wording or inferred interpretation)
- Include source citations with URL and the specific symbol searched.

6. Add implementation guidance when requested.
- Map normative terms to local model/code fields.
- Call out assumptions and unresolved ambiguities.
- Suggest follow-up checks if the model is silent.

## Decision Rules
- If browser and XML disagree, prioritize XML and report the mismatch.
- If term not found in v2.8 XML:
  - Retry with aliases and parent package terms.
  - Verify version-specific naming differences.
  - Report not found explicitly instead of guessing.
- If constraint is implied but not explicit, mark it as inferred.

## Quality Checklist
- Answer includes at least one normative citation when claiming a rule/constraint.
- Terminology matches exact model naming at least once.
- Any uncertainty is labeled, not hidden.
- Version is stated (default: MTConnect model v2.8).
- Output separates facts from interpretation.

## Output Template
Use this structure for final responses:

- Question: <user intent in one line>
- Normative finding(s):
  - <term>: <definition/role>
  - Context: <package/class relationship>
  - Constraint(s): <explicit multiplicity/type/rule or "none explicit">
- Informative notes:
  - <browser wording or interpretation>
- Sources:
  - <URL> (symbol(s): <name>)
- Confidence:
  - High | Medium | Low with a one-line reason

## Reference Material
- [Lookup sources and query patterns](./references/lookup-sources.md)
