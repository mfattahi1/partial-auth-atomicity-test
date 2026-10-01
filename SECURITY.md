# Security and responsible use

This repository is intended for authorized ECU lab testing, training, and research.

The public version intentionally does **not** contain:

- OEM-specific authentication routines
- real certificates or private keys
- production CAN identifiers
- raw ECU captures or customer data
- brute-force, flashing, fuzzing, or persistence functionality

The privileged probe is a dry run unless `--execute-reset` is explicitly provided.
Only use live mode on systems you own or are authorized to test.
