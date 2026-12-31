# Test data and environments

## Classify by purpose and lifetime

Ask who needs the data outside the test, who can change it and when it may
be discarded. Keep runnable inputs near the code that consumes them. A
catalogue explains how to find and use them. Paths below illustrate one
layout. Preserve existing project conventions.

| Resource | Owner and example location | Lifecycle |
| --- | --- | --- |
| Required product reference values | Product delivery, schema migrations or deployment resources | Version and upgrade with the product. Test the supported initialization path. |
| Developer or demo seed | Environment owner, `tools/seed/development/` or `tools/seed/demo/` | Explicit opt-in, repeatable in the named disposable environment. No test may silently depend on a populated demo. |
| Builder or fixture | Test support, `tests/support/builders/` and `tests/support/fixtures/` | Builder creates a valid object with explicit relevant overrides. Fixture acquires a scoped service, clock or store and releases it. |
| Double and example response | Test support, `tests/support/doubles/` and `tests/data/external-responses/` | Separate behavior from sanitized payloads. Pin the provider contract and cover rejection, delay and invalid data where relevant. |
| Scenario inputs | Case owner, `tests/data/scenarios/` | Keep stable, meaningful values close to the case. Link the expectation to a rule independent of the generator. |
| Regression input | Defect owner, `tests/data/regression/` | Minimize and synthesize the failure shape. Record the behavior and why the case must survive. |
| Volume and workload | Performance owner, `tests/performance/` | Version generators, distributions, profiles, scripts and seed. Generate disposable bulk data outside version control. |
| Run artifacts | Evidence owner, controlled artifact store | Tie to a run and retention policy. Exclude credentials, raw identities and unnecessary captures. |

A “mock data” directory can hide several of these duties. Distinguish
immutable examples, mutable test state, scripted interactions and a test
environment. A shared builder should provide neutral defaults. Keep the
interesting counter, timestamp, actor relationship or edge value visible
at the use site.

## A catalogue that can be used during a failure

Start with a row per reusable dataset or setup recipe. Split out details
only when a row becomes hard to follow.

| ID and revision | Consumers and owner | Preconditions and creation | Isolation and repeat | Cleanup and recovery |
| --- | --- | --- | --- | --- |
| cart-empty v2 | Checkout E-4, checkout tests | Supported schema, synthetic shopper, builder with no items. Verify count is zero. | One tenant per run and worker. Retrying a case uses a fresh cart. | Fixture deletes only its leased cart. A janitor can expire the lease after checking ownership. |
| quote-late v1 | Delivery I-2, shipping adapter | Provider contract v3, scripted late response. Confirm the route is the isolated double. | Unique correlation ID and queue per case. Reset clock and pending deliveries. | Stop the double and discard its queue. Preserve redacted timing on timeout. |

Link the exact input, generator or fixture, expected-value source, allowed
environments, dependencies in order, schema/version check, provenance,
sensitivity, expected size, expiry and change owner. For large fixtures
record the generator version, seed, distribution and output check. A seed
alone cannot reproduce a changed algorithm or concurrent schedule.

## Make a setup safe to retry

1. Check the resolved target, disposable environment marker, account,
   privileges and storage namespace before creating data. Refuse uncertain
   identity or ownership. A test switch in a command is weak evidence.
2. Establish the supported schema and product reference data. Acquire a
   run/worker/case lease and record created IDs as each step succeeds.
   Give parallel cases distinct stores or namespaces, clocks, paths, queues
   and external keys. A race test deliberately shares only the contested
   resource among its participants.
3. Prepare the minimum state. Check preconditions through an independent
   observation. Define whether repeated setup reuses immutable data, creates
   new state or resets an owned partition. Avoid global truncate, a shared
   mutable demo account or assuming a transaction spans another process.
4. On partial setup, cancellation or assertion failure, capture sanitized
   evidence and release owned resources in reverse dependency order.
   A retry of cleanup must tolerate a missing owned record without touching
   a reused ID. Recheck the lease and generation before removing anything.
5. After process loss, use the recorded lease and expiry for bounded recovery.
   Quarantine unknown leftovers for the environment owner. Log cleanup
   failure separately from the assertion. Verify an unrelated worker's
   sentinel survives and the case can start cleanly again.

Prefer synthetic inputs. Apply the same controls to exported responses,
logs, screenshots, traces and backups. Never commit live credentials,
production dumps or identifying payloads to make a test convenient.
