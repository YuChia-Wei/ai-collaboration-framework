# Language and contracts

## Start at the public boundary

Follow one input from the public entry to the state owner, commit point and
observable result. Inspect which paths can construct the state, bypass
validation or publish an effect early. Keep the smallest visibility consistent
with real callers. A private field protects direct construction through that
path. A public conversion, deserializer or mutable accessor can still admit
an invalid value.

- A module boundary can hide details. `pub(crate)` allows access across the
  crate subject to path visibility. Check re-exports and actual call sites
  before widening visibility for a test.
- Use a newtype where units or identities would otherwise be interchangeable.
  Keep construction and conversion explicit at the boundary. A type alias
  alone leaves the two underlying types interchangeable.
- A trait can isolate a real dependency or vary a policy. A private function,
  concrete type or enum can be enough for a closed choice. Check whether
  callers need generics, dynamic dispatch or simply a narrower operation.
  A trait declaration cannot establish a transaction or runtime topology.

## Keep the transaction owner visible

For “extend the loan and record its receipt,” trace who starts the transaction,
checks the expected revision, writes the loan and original decision, commits
and reports the result. Verify that both writes use the same transaction.
A helper that opens another connection or commits early can break atomicity
even when its signature accepts a valid borrow.

A callback bounded by `FnOnce` permits consumption by a call. The owner can
drop it without calling it. A surrounding retry can create another closure
for another attempt. Check invocation, retries, rollback, uncertain commit
and duplicate effects separately. If effects must follow commit, identify
the delivery and recovery mechanism actually selected by the project.

## Preserve outcomes

When the contract distinguishes them, `Result<Option<Decision>, ReadError>`
has three branches. `Ok(Some(decision))` can carry an earlier acceptance
**or** refusal. `Ok(None)` means a successful read found nothing.
`Err(error)` leaves the outcome unknown. Calling `.ok().flatten()` merges
the latter two. Only the product contract can justify a retry. Include the
request identity and keep the original decision when state advances.

Use `?` or explicit matching where it preserves the required distinction.
Check what a conversion drops. Returning an empty collection, defaulting a
field or catching every error at one layer can turn a failed read into a
successful response. Preserve useful context without exposing internal
or sensitive details. Identify the invariant before relying on `unwrap` or
`expect` in a reachable path.

## Validate the representation at the right time

- Distinguish an omitted field, explicit null, zero and an empty value if
  the contract does. A decoder can merge them. If duplicate keys must be
  rejected, check while entries are still observable, before collecting
  them into a map or normalizing names. Test the raw serialized input.
- A `String` holds UTF-8. `len()` counts bytes, `chars().count()` counts
  Unicode scalar values and `encode_utf16().count()` counts UTF-16 code
  units. A visible grapheme can contain multiple scalars. Name the unit
  for limits, offsets and cursors. Use checked boundaries before slicing.
- For a signed input becoming an index, validate the permitted range and
  use `TryFrom` for representability. For an offset plus a length use
  `checked_add` and verify the end is inside the buffer. A successful
  conversion does not ensure the business limit. Select explicit overflow,
  precision and rounding behavior.

For a review, name one input that distinguishes the candidate from the
contract. Check the failure at the real boundary and inspect durable effects
as well as the return value.

Further reading includes the Rust Reference on [visibility](https://doc.rust-lang.org/reference/visibility-and-privacy.html)
and the standard library entries for [FnOnce](https://doc.rust-lang.org/std/ops/trait.FnOnce.html),
[Result](https://doc.rust-lang.org/std/result/enum.Result.html) and
[String](https://doc.rust-lang.org/std/string/struct.String.html).
