---
name: verify-exnode
description: Prove an exnode change works on the real binary. Use before calling any behaviour change done, and to collect the evidence a PR needs.
---

# verify-exnode

Run the whole gate, cheapest first, and stop at the first failure:

```fish
cargo test --workspace --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
npm ci --prefix tools/gate          # once per checkout
python3 -I tools/gate/ratchet.py
python3 -I tools/gate/featuregraph.py check
source scripts/verify.fish; ex_verify
```

`ex_verify` builds the binary and drives it against `scripts/verify_stub.py`, a stand-in hub and
Ollama on localhost. Its scenarios: `init` writes a 0600 key; `doctor` passes a patched loopback
backend; `doctor` refuses and `run` exits 78 on a vulnerable Ollama; `doctor` refuses an exposed
backend; `doctor` fails a key file others can read. Evidence lands in `target/verify/`.

When the change adds behaviour, add a scenario to `scripts/verify.fish` that fails without the
change, name it in `[checks]` of `features.toml`, and attach it to the feature.

Evidence for the PR:

- the commands above and their result lines;
- `target/verify/SUMMARY.txt`;
- for a bug fix, the failing output before the fix and the passing output after;
- the output of `python3 -I tools/gate/featuregraph.py affected --git origin/main`, which names the
  features touched and whether the change needs the owner's approval.

"Inconclusive" is not a pass. If a scenario cannot run here, say which one and why.
