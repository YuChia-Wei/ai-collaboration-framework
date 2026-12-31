# Lifetimes and effects

## Decide what must stay alive

Draw a short timeline for the caller, the pending operation, its data and the
receiver. Mark who can still write after the caller returns. Check the value
behind a handle as well as the handle itself.

| Need | A possible representation | Question to verify |
| --- | --- | --- |
| Temporary read or exclusive edit | `&T` or `&mut T` | Does the borrow end before suspension, re-entry or a second access? |
| Transfer the only owner | Move an owned value | What happens on early return, failed send or cancellation? |
| Independent snapshot | Copy the relevant fields or clone owned data | Is the copy deep enough for the intended isolation? How large and frequent is it? |
| Shared identity | `Arc<T>` when cross-thread sharing is required and the types permit it | Does the clone still point at mutable shared state? Who orders updates? |
| Non-owning callback | `Weak<T>` plus a current instance and request check | Can an old receiver still be alive when a new one replaces it? |

A `move` closure can move a reference. The borrowed data still has to live
long enough. A `'static` bound on a type does not keep a particular value
alive forever. Cloning can be the clearest way to take a small snapshot or
release a lock before work. Cloning a shared pointer keeps the same allocation.
Measure before changing a cheap copy into more lifetime or locking complexity.

## Follow work past the return

1. Identify the start point, cancellation signal, operation identity, commit
   point and completion observer. Inspect the selected executor or API.
   Dropping a receiver can leave the producer running. Dropping a standard
   thread's `JoinHandle` detaches the thread. A task handle from another
   runtime can have different semantics.
2. Check what is held across blocking calls, callbacks and `.await`. Where
   appropriate, copy the needed state, release the guard, do the work and
   recheck identity and revision before publishing. Verify concurrent
   changes cannot invalidate the earlier decision.
3. Distinguish “no longer display this result” from “the write was undone.”
   A failed reply can follow a completed write. Query the original receipt
   before assuming a retry is safe. Test cancellation on both sides of the
   last reversible point.
4. For an update to a view, confirm the weak reference still upgrades, the
   allocation or generation is current and the request is still relevant.
   Recheck in the receiving context immediately before mutation. Keep the
   check and mutation serialized with replacement. An earlier check before
   dispatch leaves a race. Include two requests on one instance, a replacement
   with the same visible key and an old instance kept alive by another owner.
5. At shutdown, identify who stops accepting work, requests cancellation,
   drains or joins outstanding tasks and observes failures. Bounded tests
   need a way to know the worker actually reached the critical point.

## Unsafe code and foreign interfaces

For each `unsafe` operation state the preconditions and where the caller
or wrapper establishes them. Inspect the ABI, representation, alignment,
initialized length, aliasing, ownership transfer, deallocator, pointer
validity and thread affinity. A null check alone cannot prove these.
Specify how failures and panics are contained at the agreed ABI boundary.

For callbacks from another library, determine whether deregistration prevents
new callbacks and whether in-flight calls can still use the context. Retain
the context until the library's contract and synchronization prove quiescence.
A weak reference inside a freed callback context cannot make the initial
pointer dereference safe. A safe public wrapper has to maintain these
conditions on success, partial setup and teardown.

See the standard library documentation for [Weak](https://doc.rust-lang.org/std/sync/struct.Weak.html)
and [JoinHandle](https://doc.rust-lang.org/std/thread/struct.JoinHandle.html)
and the Rustonomicon discussion of [foreign interfaces](https://doc.rust-lang.org/nomicon/ffi.html).
