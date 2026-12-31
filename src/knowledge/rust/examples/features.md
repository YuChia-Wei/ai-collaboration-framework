# One member borrows a feature from a sibling

In an empty disposable directory, create the seven files below. Use a
toolchain supporting edition 2024 and resolver 3. All dependencies are local.
The intentionally incomplete declaration belongs only in this experiment.

### `Cargo.toml`

```toml
[workspace]
resolver = "3"
members = ["shared", "preview", "exporter"]
```

### `shared/Cargo.toml`

```toml
[package]
name = "shared"
version = "0.1.0"
edition = "2024"

[features]
text = []
```

### `shared/src/lib.rs`

```rust,ignore
#[cfg(feature = "text")]
pub fn title() -> &'static str { "hello" }
```

### `preview/Cargo.toml`

```toml
[package]
name = "preview"
version = "0.1.0"
edition = "2024"

[dependencies]
shared = { path = "../shared", features = ["text"] }
```

### `exporter/Cargo.toml`

```toml
[package]
name = "exporter"
version = "0.1.0"
edition = "2024"

[dependencies]
shared = { path = "../shared" }
```

### `preview/src/lib.rs` and `exporter/src/lib.rs`

Use this same file in both members.

```rust,ignore
pub fn output() -> &'static str { shared::title() }

#[test]
fn visible_title() { assert_eq!(output(), "hello"); }
```

## Reproduce and fix

Run each command separately from the workspace root. The first invocation
creates the local lock file. Keep the failing diagnostic.

```text
cargo test --offline --workspace --lib
cargo tree --frozen --workspace -e features -i shared
cargo check --frozen -p exporter
```

Both `visible_title` tests should pass together. In the workspace graph
`preview` enables `text` on `shared`. The isolated check should fail at
`shared::title()` because that item is gated off. A missing toolchain or
unrelated failure does not reproduce this defect.

For this example the exporter needs the function unconditionally. Change
only its dependency line in `exporter/Cargo.toml`.

```toml
shared = { path = "../shared", features = ["text"] }
```

```text
cargo check --frozen -p exporter
cargo test --frozen -p exporter --lib
cargo test --frozen --workspace --lib
cargo tree --frozen --workspace -e features -i shared
```

Expect the isolated check, the one isolated test and both workspace tests
to pass. Confirm that `exporter` itself now requests `text`. If a real
feature is optional, consider gating the caller and checking both supported
paths. Enabling every feature would hide the original problem.
