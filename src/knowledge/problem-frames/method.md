# Reason about a problem in its world

This compact interpretation uses original wording and examples. It is a lens
for reasoning, not a mandatory development process or replacement for the sources.

## World, machine and phenomena

Describe the desired change in the problem world: people, devices and existing
systems whose observable behaviour matters. Name the machine to be built and
the given domains outside its design authority. An existing software service
can be a given domain; an adapter cannot dictate its private state or decisions.
A person can choose whether to act, so cooperation needs an explicit assumption.

For every interface list shared phenomena (events or states), controllers,
observers and interpretation. The machine controls request submission; the
external service controls its own decision. Receiving bytes makes a report
observable, but interpreting it requires identity, correlation and a contract.
Internal variable names do not create shared facts. Explain the abstraction
connecting measured or reported events to the world.

A Problem Frames domain is a selected part of that problem world. A DDD bounded
context is a model/language boundary; an aggregate is an invariant/consistency
boundary. They are not interchangeable. One external domain can span several
models. This analysis does not choose transaction or aggregate ownership;
carry unresolved model ownership questions to domain design.

## Three descriptions and the argument

- Requirement R describes desired world behaviour. Record its stakeholder source
  and acceptance status.
- World properties W describe conditions independent of the machine, including
  external protocol guarantees. Name each owner, contract revision, supporting
  observations and uncertainty. Acceptance of an assumption does not prove it.
- Specification S describes the machine's observable behaviour at interfaces.
  Derive it from accepted R and W, preserving external promises as assumptions.

Ask whether S together with W suffices for R. Trace each requirement to machine
clauses, world assumptions and proposed or observed evidence. Schema conformance
alone cannot establish this argument. If W changes, revisit affected clauses and
return feasibility conflicts or changed requirements to the appropriate owner.
A test result covers only its actual environment and observations.

Commanded behaviour is useful when an operator's request should change a given
domain. Information display asks whether presented information reflects another
domain. These subproblems may interact: correct submission does not ensure an
accurate completion display. Analyze ordering and interference when composing
them; separate successes do not prove the composition. A late success after a
timeout refutes a rule that local timeout necessarily means external failure.
Do not force all tasks into commanded behaviour or a formal CBF snapshot.

## Choose the work that is needed

Ordinary framing from caller sources often suffices: actor, outcome, boundary,
examples and unresolved decisions. Read this method when established target
selection and task context make world/interface reasoning useful. If absent,
continue ordinary requirements/specification work; disclose requested method
coverage as unavailable and do not install implicitly.

Use separately selected experimental `problem-frame-author` when the task or an
existing target decision calls for formal CBF authoring, review or a versioned
snapshot operation. Keep its schema and original snapshot-write authorization.
Method-only selection supplies no structural tool. Report a missing requested
checker rather than claiming a formal result. Structural conformance does not
prove semantic adequacy, world assumptions or runtime behaviour.

Select the appropriate `spec-compliance-validator` operation for validation
planning, semantic review or assessment of authentic execution evidence, with
explicit criteria and evidence. General specification validation remains usable
without a CBF author. Delegate only under target authority and preserve evidence
limits. Take the accepted R/S/W trace and uncertain assumptions to software
architecture for design feasibility; this lens does not choose ports, retries,
messaging or failure policy.

## Primary sources

- Hall, J. G., Jackson, M., Laney, R. C., Nuseibeh, B. and Rapanotti, L. (2002),
  *Relating Software Requirements and Architectures Using Problem Frames*,
  IEEE RE'02, section 2, DOI 10.1109/ICRE.2002.1048516.
  [Author manuscript](https://oro.open.ac.uk/3334/4/re02.hall.pdf).
  Section 2 grounds domains, shared phenomena, control and the frame concern;
  section 2.1 discusses architectural support as an extension.
- Jackson, M. (2005), *Problem frames and software engineering*, Information
  and Software Technology 47, 903–912, DOI 10.1016/j.infsof.2005.08.004.
  [Article](https://files.ifi.uzh.ch/rerg/amadeus/teaching/courses/ase_ss07/Jackson2005.pdf).
  Sections 2–3 distinguish machine/world, requirement/specification and world
  properties. The perspective does not impose a fixed development sequence.

The dispatch case, evidence checklist and skill routing are this package's
application of those ideas, not the authors' protocol or tool endorsements.
No text or figures are reproduced.
