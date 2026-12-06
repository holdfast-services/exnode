# exnode: working agreement for agents

exnode is the Holdfast Exchange node agent (see README.md). This repository is published from the
exchange's main source tree (holdfast-exchange), where the node and this gate are edited (the gate
under `public/`). A change made here is applied there too, or the next export overwrites it.

## Done means

A change is done when all of these hold, and the PR shows the evidence:

1. `cargo test --workspace --locked` passes.
2. `cargo clippy --workspace --all-targets --locked -- -D warnings` passes.
3. `python3 -I tools/gate/ratchet.py` reports no new findings (run `npm ci --prefix tools/gate` once first).
4. `python3 -I tools/gate/featuregraph.py check` passes: every new source file belongs to a feature in
   `features.toml`, and every test you add for a feature is named there.
5. For a behaviour change, `fish -c 'source scripts/verify.fish; ex_verify'` passes, and you paste
   `target/verify/SUMMARY.txt` into the PR. A bug fix also shows the failing output from before the fix.
6. The PR description ends with an executive architectural summary: what was built and how it plugs
   into the existing crates, CI and release.

## Rules that are checks, not advice

Corrections become checks. When a review or the owner corrects something, add a rule in `lint/rules`
with valid and invalid examples in `lint/rule-tests`, or a test, rather than a line here.
Current rules: no unwrap/expect outside tests, no logging of prompts or output, HTTP clients only in
backend.rs, hub_client.rs and doctor.rs, never listen on a port, no comments that excuse a shortcut.
Existing findings are grandfathered in `lint/baseline.json`, which may only shrink.

## High-risk paths

Every file of a `risk = "high"` feature in `features.toml` (listed in `docs/FEATURES.md`) waits for the
owner's approval: signing and identity, billing types, the hub client, job serving and receipts, safety
checks, the key file, the installer and packaging, the release, dependencies, and the gate itself.
Do not change the gate (CI, lint rules, baseline, features.toml) to make a change pass.

## Conventions

- Scripts for people are fish (`scripts/*.fish`); scripts CI runs are POSIX sh or Python standard library.
- Never log prompts, outputs, keys or tokens. URLs are printed through `display_url`.
- `rust-toolchain.toml` pins the release toolchain; do not change it outside a release PR.
