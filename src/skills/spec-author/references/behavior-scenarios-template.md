# Default Behavior Scenarios outline

Portable prose guidance for `draft` or `normalize`, used directly for standalone
histories or embedded in a System Specification/product behavior manual. Honor
the target's selected format, IDs, authority and destination. Include only useful
sections; this outline requires no knowledge package, schema, runtime or tool.

```markdown
# <Business flow / Behavior Scenarios>

## Scope, sources and authority

- Subject, exclusions, audience and maintainer:
- Scenario ID/version and status: <exploratory / accepted / observed / conflicted>
- Source requirements/contracts/accepted examples: <IDs, revisions, sections, status>
- Rule and scenario decision owners; authorized editors:
- Object identities and data meanings: <quantities/units, documents, state meanings>
- General System Specification / human reading entry: <existing links or explicit gaps>

## <Scenario ID>: <representative normal or rejection history>

- Basis and purpose: <sourced expected case; no inference of a universal rule>
- Starting state and retained documents:
- Completion/observation points: <acceptance, waiting, confirmed completion as sourced>

| Step ID / source IDs | Same object / before values and documents | Action, command or event / inputs | Expected after values, effects and preserved documents | Next legal/rejected action and guard | Confirmation status |
| --- | --- | --- | --- | --- | --- |
| <ID> | <identity and quantities> | <trigger and amount> | <independently derived; distinguish pending from completed> | <condition/source> | <status> |

<Include relevant sourced normal/rejection branches. Rejection records unchanged
values/documents and prohibited new effects only where specified. Unknown audit,
retry, ordering, timeout or side effects remain unknown; do not invent them.
A display label does not replace the quantities or guards deciding the next action.>

## Discovery and unresolved decisions

| Case / claim ID | Source and status | Missing policy or conflicting claim | Impact | Designated decision owner / evidence needed |
| --- | --- | --- | --- | --- |
| <ID> | <basis> | <question> | <affected steps> | <owner or unresolved> |

<An accepted example may establish this case if target authority permits.
It does not establish all cases; preserve conflicts pending the designated owner.>

## Verification links and change impact

- Related test-design IDs or missing verification decisions:
- Actual implementation/test/evidence references and revision, or not implemented/not run:
- Affected rules, steps, designs and evidence when expectations change:
```

Engineering verification adds risk, boundary, data, method, independent oracle
and observations under `test-designer`; this outline describes product behavior.
Implementation and actual results retain separate identities and statuses.
