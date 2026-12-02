# Feature graph

Generated from `features.toml` by `tools/gate/featuregraph.py render`; do not edit by hand.
CI fails if this file is stale, if a source file belongs to no feature, or if a named test,
lint rule or check does not exist.

16 features, 73 tests, 1 with no evidence yet, 49 high-risk files.

```mermaid
flowchart LR
  billing_models["Job and billing types<br/><small>tests 2 · lint 1 · checks 1</small>"]:::high
  dependencies["Dependencies and toolchain<br/><small>tests 0 · lint 0 · checks 2</small>"]:::high
  hub_client["Signed hub client<br/><small>tests 0 · lint 2 · checks 0</small>"]:::high:::gap
  install_packaging["Installer and system packaging<br/><small>tests 0 · lint 0 · checks 1</small>"]:::high
  job_serving["Job serving and receipts<br/><small>tests 2 · lint 2 · checks 1</small>"]:::high
  key_file["Private key file<br/><small>tests 2 · lint 0 · checks 3</small>"]:::high
  node_identity["Node identity and signatures<br/><small>tests 4 · lint 1 · checks 1</small>"]:::high
  reproducible_release["Reproducible signed releases<br/><small>tests 0 · lint 0 · checks 2</small>"]:::high
  safety_checks["Safety checks and advisories<br/><small>tests 8 · lint 1 · checks 3</small>"]:::high
  verify_gate["The verify gate<br/><small>tests 5 · lint 0 · checks 2</small>"]:::high
  cli_enroll["CLI and enrollment<br/><small>tests 1 · lint 1 · checks 3</small>"]:::medium
  guided_setup["Guided setup<br/><small>tests 10 · lint 2 · checks 1</small>"]:::medium
  local_backend["Local inference backends<br/><small>tests 9 · lint 2 · checks 1</small>"]:::medium
  node_config["Node configuration<br/><small>tests 2 · lint 0 · checks 1</small>"]:::medium
  serving_schedule["Serving hours, schedules and pause<br/><small>tests 28 · lint 1 · checks 1</small>"]:::medium
  doctor["exnode doctor<br/><small>tests 0 · lint 0 · checks 4</small>"]:::low
  hub_client --> node_identity
  job_serving --> hub_client
  job_serving --> local_backend
  job_serving --> safety_checks
  job_serving --> billing_models
  job_serving --> serving_schedule
  safety_checks --> local_backend
  safety_checks --> node_config
  cli_enroll --> job_serving
  cli_enroll --> doctor
  cli_enroll --> key_file
  guided_setup --> cli_enroll
  guided_setup --> hub_client
  guided_setup --> local_backend
  guided_setup --> node_config
  serving_schedule --> safety_checks
  serving_schedule --> node_config
  doctor --> safety_checks
  doctor --> key_file
  doctor --> node_config
  classDef high stroke-width:3px
  classDef medium stroke-width:1.5px
  classDef low stroke-width:1px
  classDef gap stroke-dasharray: 5 5
```

Thick border: high risk.  Dashed: no tests or checks yet.

| Feature | Risk | Tests | Lint rules | Checks | Code |
|---|---|---|---|---|---|
| **Job and billing types** (`billing-models`) | high | 2 | rust-no-unwrap | ci-tests | `crates/ex-common/src/models.rs` |
| **Dependencies and toolchain** (`dependencies`) | high | 0 | - | ci-cargo-deny, ci-clippy | `Cargo.lock`, `Cargo.toml`, `crates/ex-common/Cargo.toml`, `crates/exnode/Cargo.toml`, `deny.toml` |
| **Signed hub client** (`hub-client`) | high | 0 | rust-network-boundary, rust-no-unwrap | - | `crates/exnode/src/hub_client.rs` |
| **Installer and system packaging** (`install-packaging`) | high | 0 | - | ci-shell-parse | `crates/exnode/Dockerfile`, `packaging/README.md`, `packaging/bundle-README.txt`, `packaging/bundle.sh`, `packaging/node.toml`, `packaging/notices.py`, `packaging/systemd/exnode.service`, `packaging/sysusers.d/exnode.conf`, `packaging/tmpfiles.d/exnode.conf`, `scripts/install.sh` |
| **Job serving and receipts** (`job-serving`) | high | 2 | rust-no-content-logging, rust-no-unwrap | ci-tests | `crates/exnode/src/agent.rs` |
| **Private key file** (`key-file`) | high | 2 | - | ci-tests, verify-init-key, verify-key-mode | `crates/exnode/src/keyfile.rs` |
| **Node identity and signatures** (`node-identity`) | high | 4 | rust-no-unwrap | ci-tests | `crates/ex-common/src/identity.rs` |
| **Reproducible signed releases** (`reproducible-release`) | high | 0 | - | ci-reproducible, release-signed | `.github/workflows/release.yml`, `rust-toolchain.toml`, `scripts/build-release.sh`, `scripts/release-check.fish`, `scripts/zig-requirements.txt` |
| **Safety checks and advisories** (`safety-checks`) | high | 8 | rust-never-listen | ci-tests, verify-refuse-vuln, verify-refuse-exposed | `crates/exnode/src/advisories.rs`, `crates/exnode/src/checks.rs`, `crates/exnode/src/exposure.rs` |
| **The verify gate** (`verify-gate`) | high | 5 | - | ci-lint-ratchet, ci-feature-graph | `.claude/skills/verify-exnode/SKILL.md`, `.github/workflows/ci.yml`, `features.toml`, `lint/baseline.json`, `lint/rule-tests/rust-network-boundary-test.yml`, `lint/rule-tests/rust-never-listen-test.yml`, `lint/rule-tests/rust-no-content-logging-test.yml`, `lint/rule-tests/rust-no-excuse-comments-test.yml`, `lint/rule-tests/rust-no-unwrap-test.yml`, `lint/rules/rust-network-boundary.yml`, `lint/rules/rust-never-listen.yml`, `lint/rules/rust-no-content-logging.yml`, `lint/rules/rust-no-excuse-comments.yml`, `lint/rules/rust-no-unwrap.yml`, `scripts/verify.fish`, `scripts/verify_stub.py`, `sgconfig.yml`, `tools/gate/featuregraph.py`, `tools/gate/package-lock.json`, `tools/gate/package.json`, `tools/gate/ratchet.py` |
| **CLI and enrollment** (`cli-enroll`) | medium | 1 | rust-no-unwrap | ci-tests, verify-init-key, verify-refuse-vuln | `crates/exnode/src/enroll.rs`, `crates/exnode/src/main.rs` |
| **Guided setup** (`guided-setup`) | medium | 10 | rust-no-unwrap, rust-network-boundary | ci-tests | `crates/exnode/src/setup.rs` |
| **Local inference backends** (`local-backend`) | medium | 9 | rust-no-content-logging, rust-network-boundary | ci-tests | `crates/exnode/src/backend.rs` |
| **Node configuration** (`node-config`) | medium | 2 | - | ci-tests | `crates/exnode/src/config.rs` |
| **Serving hours, schedules and pause** (`serving-schedule`) | medium | 28 | rust-no-unwrap | ci-tests | `crates/ex-common/src/schedule.rs`, `crates/exnode/src/duty.rs`, `crates/exnode/src/hours.rs` |
| **exnode doctor** (`doctor`) | low | 0 | - | verify-doctor-ok, verify-refuse-vuln, verify-refuse-exposed, verify-key-mode | `crates/exnode/src/doctor.rs` |

## Gaps

- **Signed hub client** (high risk): no tests or checks. Every hub request is signed over node id, timestamp, nonce and body.

## Checks

- `ci-tests`: CI runs cargo test for the whole workspace on every PR
- `ci-clippy`: CI runs clippy at deny level, with unsafe code forbidden
- `ci-cargo-deny`: CI checks dependency licenses, advisories and sources with cargo-deny (deny.toml)
- `ci-shell-parse`: CI parses install.sh and build-release.sh with sh -n
- `ci-reproducible`: CI builds each release target twice on separate runners and fails unless they match
- `ci-lint-ratchet`: CI runs the lint rules and their tests; findings may only shrink (tools/gate/ratchet.py)
- `ci-feature-graph`: CI validates this graph and fails when docs/FEATURES.md is stale
- `verify-init-key`: scripts/verify.fish: init writes a mode 0600 key and prints a node id
- `verify-doctor-ok`: scripts/verify.fish: doctor passes a patched Ollama on loopback
- `verify-refuse-vuln`: scripts/verify.fish: doctor refuses, and run exits 78 on, an Ollama below the advisory minimum
- `verify-refuse-exposed`: scripts/verify.fish: doctor refuses a backend listening beyond loopback
- `verify-key-mode`: scripts/verify.fish: doctor fails a key file others can read
- `release-signed`: The release workflow signs SHA256SUMS with Sigstore and attests build provenance

## High-risk paths

A change to any of these waits for the owner's approval; everything else may auto-merge
once the gate is green.

- `.claude/skills/verify-exnode/SKILL.md`
- `.github/workflows/ci.yml`
- `.github/workflows/release.yml`
- `Cargo.lock`
- `Cargo.toml`
- `crates/ex-common/Cargo.toml`
- `crates/ex-common/src/identity.rs`
- `crates/ex-common/src/models.rs`
- `crates/exnode/Cargo.toml`
- `crates/exnode/Dockerfile`
- `crates/exnode/src/advisories.rs`
- `crates/exnode/src/agent.rs`
- `crates/exnode/src/checks.rs`
- `crates/exnode/src/exposure.rs`
- `crates/exnode/src/hub_client.rs`
- `crates/exnode/src/keyfile.rs`
- `deny.toml`
- `features.toml`
- `lint/baseline.json`
- `lint/rule-tests/rust-network-boundary-test.yml`
- `lint/rule-tests/rust-never-listen-test.yml`
- `lint/rule-tests/rust-no-content-logging-test.yml`
- `lint/rule-tests/rust-no-excuse-comments-test.yml`
- `lint/rule-tests/rust-no-unwrap-test.yml`
- `lint/rules/rust-network-boundary.yml`
- `lint/rules/rust-never-listen.yml`
- `lint/rules/rust-no-content-logging.yml`
- `lint/rules/rust-no-excuse-comments.yml`
- `lint/rules/rust-no-unwrap.yml`
- `packaging/README.md`
- `packaging/bundle-README.txt`
- `packaging/bundle.sh`
- `packaging/node.toml`
- `packaging/notices.py`
- `packaging/systemd/exnode.service`
- `packaging/sysusers.d/exnode.conf`
- `packaging/tmpfiles.d/exnode.conf`
- `rust-toolchain.toml`
- `scripts/build-release.sh`
- `scripts/install.sh`
- `scripts/release-check.fish`
- `scripts/verify.fish`
- `scripts/verify_stub.py`
- `scripts/zig-requirements.txt`
- `sgconfig.yml`
- `tools/gate/featuregraph.py`
- `tools/gate/package-lock.json`
- `tools/gate/package.json`
- `tools/gate/ratchet.py`
