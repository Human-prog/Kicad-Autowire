# Security Policy

## Supported versions

The current development release is the supported version while the project is in early development.

## Reporting a vulnerability

Please report suspected security vulnerabilities privately rather than posting exploit details in a public issue.

Include:

- affected version or commit
- operating system and KiCad version
- a short description of the issue
- safe reproduction steps that do not expose private data
- the expected and observed behavior

Do not include passwords, access tokens, private project files, or other sensitive information.

## Security model

KiCad AutoWire processes local schematic and wiring-specification files. It does not need network access to perform its core function. Wiring specifications are parsed without executing user-provided code, and YAML parsing uses `safe_load`.

The application validates specification sizes and values, limits generated input dimensions, avoids writing directly over the source schematic in normal CLI operation, and uses an atomic output-file replacement strategy.

Generated schematics should still be opened and checked with KiCad ERC before being considered final designs.

## Package hygiene

Release packages must not contain Python bytecode, caches, `.egg-info` directories, temporary KiCad state, backups, or unrelated development files. The package builder performs these checks automatically.
