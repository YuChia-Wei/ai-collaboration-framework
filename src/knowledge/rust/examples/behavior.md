# Three behavioral checks with the standard library

Save a copy of this page in a disposable directory and run
`rustdoc --edition 2024 --test behavior.md` with a compatible compiler and
linker. No registry packages are used. Expect three passing examples.
For each counterexample, change just the indicated line in a fresh copy.
Require successful compilation and an assertion failure in the intended
example. Restore the original between runs. A compiler error does not test
the judgment.

## A failed read is distinct from a missing decision

The example reader distinguishes acceptance, recorded refusal, a confirmed
miss and a failed observation. The caller decides what to do next.

```rust
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Decision { Applied(u32), Refused(u32) }
#[derive(Debug, Eq, PartialEq)]
enum Lookup { Known(Decision), Missing, Unknown }

fn classify(read: Result<Option<Decision>, ()>) -> Lookup {
    match read {
        Ok(Some(d)) => Lookup::Known(d),
        Ok(None) => Lookup::Missing,
        Err(()) => Lookup::Unknown,
    }
}

for d in [Decision::Applied(2), Decision::Refused(2)] {
    assert_eq!(classify(Ok(Some(d))), Lookup::Known(d));
}
assert_eq!(classify(Ok(None)), Lookup::Missing);
assert_eq!(classify(Err(())), Lookup::Unknown);
```

Change `Err(()) => Lookup::Unknown,` to `Err(()) => Lookup::Missing,`.
The final assertion must fail. A real reader should retain useful error
details. The unit error here keeps the decision table small.

## Count the contracted unit

This fictional field has a limit of four UTF-16 code units. The sample has
one supplementary scalar, an ASCII letter and a combining mark.

```rust
fn fits(text: &str, limit: usize) -> bool {
    text.encode_utf16().count() <= limit
}

let text = "🦀e\u{301}";
assert_eq!(text.len(), 7);
assert_eq!(text.chars().count(), 3);
assert_eq!(text.encode_utf16().count(), 4);
assert!(fits(text, 4));
assert!(!fits(text, 3));
assert!(!fits("🦀e\u{301}!", 4));
```

Change `text.encode_utf16().count() <= limit` to
`text.chars().count() <= limit`. The three-unit boundary must fail.
A byte limit would reject the valid four-unit example instead.

## A live receiver can be obsolete

A serialized receiver decides whether to publish a completed request.
Different views can have the same visible key and request number. Keep
the old view alive deliberately. Then test a superseded request on the
current view, and a receiver that has gone away.

```rust
use std::sync::{Arc, Weak};
struct View { key: u32, latest: u32 }

fn accepts(sent_to: &Weak<View>, current: &Arc<View>, request: u32) -> bool {
    let Some(original) = sent_to.upgrade() else { return false };
    Arc::ptr_eq(&original, current) && request == current.latest
}

let old = Arc::new(View { key: 7, latest: 2 });
let delayed = Arc::downgrade(&old);
let current = Arc::new(View { key: 7, latest: 2 });
let active = Arc::downgrade(&current);
assert_eq!(old.key, current.key);
assert!(delayed.upgrade().is_some());
assert!(!accepts(&delayed, &current, 2));
assert!(!accepts(&active, &current, 1));
assert!(accepts(&active, &current, 2));
drop(old);
assert!(!accepts(&delayed, &current, 2));
```

Change `Arc::ptr_eq(&original, current)` to `original.key == current.key`.
The first delayed completion must be rejected even while the old view
is alive. This pure decision example assumes serialized replacement and
publication. It does not exercise an event loop, scheduling or cancellation.
