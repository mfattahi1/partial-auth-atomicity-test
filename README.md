# Partial Authentication Atomicity Test

A small Python test harness for checking an access-control property in multi-step ECU authentication flows: **an incomplete authentication sequence should not grant privileged access**.

The project is based on a test workflow developed during hands-on ECU security testing. This public version has been sanitized so that OEM-specific authentication logic, certificates, CAN identifiers, internal names, and raw lab captures are not included.

## What the test does

The original test flow was deliberately simple:

1. perform only the **first step** of a multi-step authentication sequence;
2. stop before ownership / proof-of-possession verification;
3. immediately probe a privileged UDS service;
4. record whether access was incorrectly granted before authentication completed.

For the public version, `ECUReset (0x11 0x01)` is used as the example privileged probe. It is **not transmitted by default**.

## Why atomicity matters

A multi-step authentication flow should behave atomically from an authorization perspective. Reaching an intermediate authentication state should not create a window in which privileged services become available prematurely.

A negative response to the privileged probe is consistent with the expected property. A positive response would require further investigation in the authorized lab environment.

## Safe local demo

```bash
python partial_auth_atomicity_test.py
```

The default mock adapter performs a synthetic first authentication step and leaves the privileged probe in dry-run mode.

Example conclusion:

```text
CONCLUSION | Partial-auth atomicity check | ... | RESULT: NOT_EXECUTED: run in an authorized lab with --execute-reset to evaluate atomicity.
```

## Authorized lab mode

The repository includes `auth_adapters/template_adapter.py` as a placeholder. Implement your own lab-specific first authentication step **without committing proprietary material**.

Example:

```bash
python partial_auth_atomicity_test.py \
  --channel can0 \
  --tx 0x123 \
  --rx 0x456 \
  --auth-adapter auth_adapters.my_lab_adapter \
  --execute-reset
```

`--execute-reset` is intentionally explicit because ECU reset is a disruptive operation.

## Tests

```bash
pytest -q
```

## Project origin

The core idea and test sequence come from a hands-on ECU security test: perform only authentication step 1, stop before the ownership-verification step, and check whether a privileged service is already accessible. The public version keeps that structure while removing project-specific implementation details.

## Responsible use

Use only on systems you own or are explicitly authorized to test. See [SECURITY.md](SECURITY.md).
