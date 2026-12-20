# MTConnect Lookup Sources

## Primary Sources
- Model browser: https://model.mtconnect.org
- Normative v2.8 SysML XML: https://model.mtconnect.org/Version2.8/MTConnectSysMLModel_V2.8.xml

## Search Patterns
Use these term variations while searching:
- Exact symbol: `DataItem`, `Component`, `Composition`, `Observation`
- Lowercase variants: `dataitem`, `component`
- Plurals/synonyms: `conditions`, `events`, `samples`
- Parent context: `Devices`, `Streams`, `Assets`, `Interfaces`

## Constraint-Oriented Queries
When the user asks for rules, prioritize checks for:
- Attribute presence/optionality
- Type bindings and inheritance
- Relationship multiplicity/cardinality
- Enumerations/allowed values

## Evidence Rules
- Treat the XML model as normative for structural/model assertions.
- Treat browser prose/navigation as informative guidance.
- If a statement is not explicit in XML, label as inferred.
