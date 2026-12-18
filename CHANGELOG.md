# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.8.1] - 2026-12-18

### Fixed

- Restricted live tracing and kdump setup to human operators in both languages.
  Agents check inherited context before delegating private evidence.
- Filter scheduler events by the selected task before enabling collection.
  Tracing examples reject placeholder targets, keep return probes inside the
  bounded capture and report cleanup failures with a nonzero exit status.

## [1.8.0] - 2026-12-18

### Added

- Parallel evidence collection using built-in subagents after a single skill
  install. OpenClaw, Codex, Claude Code, Antigravity and Qoder share a task
  and return format. The parent verifies findings and completes unavailable
  checks sequentially. Named roles remain optional.
- Separate briefs for sanitized excerpts and authorized offline wrapper
  queries. Added an optional Qoder project role and standalone archive tests.
- Two restricted wrapper operations, `cpu-backtrace` for one CPU and
  `inspect-field` for a direct structure member's offset or value.
- Four bilingual case studies on NFSv4 callback lifetime, RAID5 waits,
  ARM64 register evidence and a reverted SRP fix. The repository also includes
  an 86-case Lore index, a diagnostic review and ten paired exercises.

### Changed

- The investigation workflow now tracks observation times, missing wait
  dependencies, target-build patch status and actual failure-path coverage.
- Triage highlights early warnings, RCU stalls, blocked tasks and list damage,
  and reports how many matches were omitted from the event index.

### Fixed

- Parse the `ps -m` task state so `[UN]` waiters are retained and command names
  cannot masquerade as blocked tasks. Flag empty or unrecognized output.

## [1.7.1] - 2026-12-18

### Changed

- Restored GitHub repository and issue tracker links directly below the title
  in both English and Chinese skill guides.

## [1.7.0] - 2026-12-06

### Changed

- Restructured `SKILL.md` for progressive loading: it now holds only the common
  material (evidence rules, safety contract, wrapper directives, core workflow)
  plus a load-on-demand routing table, shrinking from 477 to about 160 lines.
  Command tables, `bt` and context notes, scenario recipes, the dangerous-command
  table, leak triage, and package guidance moved into the references.
- Moved the ARM64 deep-dive references to `references/arch/`.

### Added

- `references/arch/x86_64.md` and `references/arch/arm64.md`: one entry file per
  architecture with identical section numbering (loading, address parameters,
  fault decoding, registers, stacks and unwinding, argument and lock recovery,
  pointer pitfalls, deep dives). x86_64 notes were verified against kernel
  sources and are registered in `references/sources.md`.
- Chinese reading copies under `references/zh/` for every reference, and an
  English `references/` version of the four previously Chinese-only files.
  English is canonical for agents; `SKILL_CN.md` mirrors the new `SKILL.md`.
- `.github/tests/test_bilingual_alignment.py`, run in CI, checks that each
  English/Chinese pair keeps the same headings, code commands, table shapes,
  list items, links, anchors and file references, and that `SKILL.md` stays
  within 200 lines.
- `references/debug-tools-guide.md` §8.5: three-layer memory-leak triage.

### Packaging

- The runtime whitelist grows from 14 to 29 files.

## [1.6.1] - 2026-12-05

### Security
- Declare the scope explicitly in both manifests: agent workflow is offline and read-only; live-host tracing, detector controls, package installation, and kdump setup are human-operator reference only.
- Mark every live-host command block (kdump service/GRUB/package steps, SysRq, kmemleak and lock_stat controls, tracefs, kprobe and fail-nth recipes) `OPERATOR-ONLY` beside the commands.
- Replace the Chinese manifest's copyable `sudo` install block with the same non-privileged table as the English manifest.
- Clarify in the trigger description that agents run only the offline wrapper.

## [1.6.0] - 2026-12-05

### Added
- Add `references/parallel-analysis.md`: an optional read-only subagent fan-out protocol (four evidence lanes, self-contained brief template, uniform return format) with notes for Claude Code, Codex, Antigravity, and OpenClaw. The main agent keeps ownership of the conclusion, and platforms without subagents run the same lanes sequentially.

### Changed
- Runtime whitelist grows from 13 to 14 files.
- Shrink `SKILL.md` below the 500-line guidance by condensing package installation and human-only session-control sections.
- Shorten the trigger description and point agents to the `triage` wrapper first.
- Record the agent-platform subagent documentation sources in `references/sources.md`.

## [1.5.4] - 2026-11-23

### Added
- Install with `npx skills` for Codex, Claude Code, Antigravity CLI, Cursor, and Gemini CLI.

### Changed
- Store the portable skill in a self-contained directory and render OpenClaw metadata in both release archives.
- Resolve offline analysis commands from the loaded skill directory so they also work when the agent starts in a different project directory.
- Document a copyable `npx skills` install command in both READMEs and link to the skills.sh listing.

### Fixed
- Verify repository metadata exclusions on GitHub Actions using tools available on the release runner.

### Security
- Use local sources and user-supplied evidence for known-fix and regression checks. Treat diagnostic output and supplied excerpts as untrusted data.
- Keep skill installation in the repository documentation and check manually downloaded archives against the SHA-256 digest recorded for the selected release asset.

## [1.5.2] - 2026-11-10

### Changed
- Describe the skill as general Linux kernel crash-debugging guidance for agents, with platform-neutral README installation and usage wording.
- Align both language entry points, maintainer documentation, and the issue template while preserving platform-specific installation examples and source attribution.

## [1.5.1] - 2026-11-10

### Added
- ARM64 single-bit pointer-corruption candidate validation, including effective-address reconstruction, XOR checks, same-boot address/object semantics, and limits on DDR hardware attribution.
- A sourced `generic_file_vm_ops` case study distinguishing an operations-table pointer, callback-slot address, and stored callback value, with routing from both language entry points.

### Fixed
- Preserve wrapper query failures and bounded partial diagnostics across every macro; consume complete query output before display filtering, and clean up private temporary output.
- Rank OOM candidates by RSS and allocated slab-object bytes; limit poison matches to complete data words and treat matches as hypotheses.
- Correct ARM64 KASLR overrides, runtime address derivation, raw-dump syntax, `sys` option meanings, and dump-conversion limitations against upstream sources.
- Correct distribution-specific kdump configuration, debug-symbol searches, page-owner processing, and non-destructive tracing cleanup.
- Install complete skill bundles at documented personal-skill locations instead of copying only the manifest or invoking an undocumented installer command.
- Remove unsupported causal conclusions from legacy examples, including pointer-search ownership, stack line counts, poison values, and lock waits.

## [1.5.0] - 2026-10-30

### Added
- Five evidence playbooks absent from the previous skill: KMSAN origin tracking, DMA API lifecycle checks, deterministic per-task fault injection, conditional trace freezing, and same-grace-period RCU stall comparison.
- Exa-researched upstream references, experiment prerequisites, interpretation limits, and cleanup guidance for the new methods.

### Changed
- Routed both English and Chinese entry points to the new playbooks while retaining the existing 13-file runtime whitelist and offline wrapper boundary.

## [1.4.5] - 2026-10-08

### Added
- Three sourced, offline case studies: reconstructing GRO header offsets from an Oops, tracing an InfiniBand error-path double free, and proving a filesystem writeback/memcg reclaim dependency cycle.

### Changed
- Strengthened the evidence-first workflow for NMI attribution, diagnostic overhead, and distinguishing a bisected trigger from a defect's origin.
- Aligned English/Chinese entry-point routing and both manifests for version `1.4.5`.
- Kept case-specific structure queries as authorized human offline analysis when the existing wrapper does not support them.

### Documentation
- Added a repository-level `AGENTS.md` runbook covering safe cross-distribution edits, whitelist-only packaging, GitHub releases, ClawHub pending publication, asynchronous Skill Card generation, and verifier interpretation.

## [1.4.4] - 2026-10-07

### Security
- Removed unrestricted `run`; added validated offline `read-memory`, `backtrace`, and `disassemble` operations.
- Required unprivileged execution with explicit regular-file kernel/dump inputs; rejected live proc/sys/device targets, disabled crash rc files, and rejected GDB init files.
- Validated macro argument counts, addresses, symbols, PIDs, and ARM64 parameters; enforced a complete command allowlist and literal command records.
- Clarified optional language references, user-requested installation, and locally authorized package/service changes.
- Aligned English/Chinese agent guidance and restricted GDB/interpreter examples to human offline reference.

## [1.4.3] - 2026-08-29

### Security
- Added a prominent sensitivity warning to the vmcore-format reference so readers who enter through that file still receive access-control and sanitization guidance.
- Added local safeguards for netdump and other remote dump transfers, including destination authorization, protected transport, restricted receiver access, retention, and secure disposal.
- Required external regression-search signatures to omit customer, host, path, address, credential, and proprietary-module details unless disclosure is explicitly approved.

## [1.4.2] - 2026-08-29

### Fixed
- Excluded `.gitattributes` and the tracked `.firecrawl/` research cache from `git archive` output so the clean source asset once again matches the runtime skill whitelist.
- Extended the release workflow's forbidden-path verification to fail if either path leaks into a future source archive.

## [1.4.1] - 2026-08-29

### Security
- Added an explicit live-system safety contract: agents default to offline/read-only analysis and require exact-host authorization, bounded capture, protected output, and same-session cleanup for privileged tracing or detector changes.
- Removed copy-pasteable deliberate-panic commands from the published guidance. SysRq crash and destructive kdump tests are now reserved for authorized human-operated drills with console access and a recovery plan.
- Hardened KASAN, Kprobes, Kmemleak, Lockdep, Ftrace, debugfs, and service/boot-configuration examples with local guardrails and rollback requirements in response to ClawHub verifier findings.

### Fixed
- Expanded and corrected distro-specific kdump guidance for Debian/Ubuntu, openSUSE/SLES, and RHEL/CentOS-family systems.
- Distinguished Debian's non-destructive `kdump-config test` from the potentially destructive RHEL-family `kdumpctl test`.
- Corrected the SLES/openSUSE default dump location to `/var/crash` and documented `/etc/sysconfig/kdump`, `kdump.service`, `yast2-kdump`, and SUSE debuginfo handling.
- Updated RHEL/CentOS package guidance for newer `kdump-utils` packaging and restored standard VMCOREINFO-first ARM64 analysis in the distro quick reference.
- Corrected ClawHub runtime metadata for cross-distro installs: only the universally required `crash` binary is mandatory, Linux is declared explicitly, and distro-specific helpers remain conditional.
- Updated maintainer guidance so future metadata changes do not accidentally make one distribution's helper a global ClawHub requirement.

## [1.4.0] - 2026-08-08

### Added
- `references/evidence-first-workflow.md`: evidence manifest, dump/symbol quality gates, failure timeline, crash-class routing, tool escalation matrix, hypothesis/disproof ledger, upstream regression verification, and root-cause report template.
- KFENCE and KCSAN guidance, including production-vs-development tool selection and limitations.
- pstore/ramoops, SysRq capture, drgn automation, taint decoding, watchdog, and partial-dump considerations based on current upstream documentation.

### Changed
- `SKILL.md` / `SKILL_CN.md`: upgraded the quick start from a command sequence to an evidence-first workflow and expanded trigger coverage for lockups, races, pstore, drgn, KFENCE, and KCSAN.
- Corrected ARM64 guidance: modern kdump vmcores should use VMCOREINFO by default; explicit `-m` address parameters are a fallback for raw or damaged dumps, not a universal requirement.
- `references/debug-tools-guide.md`: modernized KASAN modes and boot parameters, removed unsupported fixed overhead estimates, and added KFENCE/KCSAN sections.
- `references/sources.md`: added the official and upstream sources used for this research pass.
- `scripts/agent-crash.sh`: expanded `triage` with a bounded high-signal event index, all-active-CPU backtraces, and module inventory.

## [1.3.2] - 2026-06-14

### Fixed
- **GitHub Release "Source code" archive leaked 27 repository metadata files.** The auto-generated `<tag>.zip` on the Release page was built by `git archive` and shipped `.github/`, `.agents/`, `.gitignore`, `LICENSE`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CLAUDE.md`, and the two `README*.md` files alongside the skill content.
  - Added `.gitattributes` with `export-ignore` for those paths so `git archive` skips them.
  - Added a `Create Clean Source Archive` step in `release.yml` that explicitly builds a clean `<tag>.zip` via `git archive` and uploads it as a release asset (defence in depth in case the auto-generated asset ever changes behavior).
  - Added a `Verify Clean Source Archive` step that inspects the produced zip and fails the build if any of the forbidden paths reappear, catching future `.gitattributes` regressions early.
- `SKILL.md` / `SKILL_CN.md`: bumped `version: 1.3.1` → `1.3.2` to match this release.

### Notes
- These paths remain in the repository (for maintainers and the GitHub project page) but are excluded from the published skill artifacts: `README.md`, `README_CN.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`, `CLAUDE.md`, `.github/`, `.agents/`. The `SKILL.md` reference to `CONTRIBUTING.md` uses a `https://github.com/...` URL, so the local file exclusion does not break that link.
- Skill consumers see exactly the same 13 files in both the `.skill` package and the new `<tag>.zip` source archive.

## [1.3.1] - 2026-06-14

### Changed
- `.github/workflows/release.yml`: removed `LICENSE` and `CONTRIBUTING.md` from the zip whitelist so the published `.skill` package contains only the skill manifest and runtime content. ClawHub defaults to MIT-0 and the registry validates the package against the skill manifest; an embedded `LICENSE` is redundant and can shadow the registry license.
- `CLAUDE.md`: synchronized the local packaging command with `release.yml` and restated the whitelist-only contract (no `LICENSE`, `CONTRIBUTING.md`, `.github/`, or any repository metadata).
- `SKILL.md` / `SKILL_CN.md`:
  - Added `version: 1.3.1` to frontmatter so the package version matches the git tag.
  - Completed `metadata.openclaw.requires.bins` with `kexec`, `kdumpctl`, `systemctl`, and `journalctl`, which are referenced throughout `references/kdump-setup-guide.md`. The English and Chinese frontmatters remain in lockstep.

## [1.3.0] - 2026-06-14

### Added
- `references/kdump-setup-guide.md`: end-to-end kdump configuration covering x86_64 and ARM64. Includes all 5 `crashkernel=` syntaxes, dump-capture kernel config per arch, `kdump.conf` field reference, sysrq triggers, `makedumpfile` dump-level bitmasks, distribution-specific commands, and troubleshooting.
- `references/arm64-crash-params.md`: derives the 4 `-m` parameters required by `crash_arm64` (`vabits_actual`, `phys_offset`, `kimage_voffset`, `kaslr`) with worked example, and compares against x86_64's VMCOREINFO-driven automatic handling.
- `references/sources.md`: full bibliography of 21 sources, with arch comparison matrix and acknowledgments.
- New case study in `references/case-studies.md`:
  - Case 11 — ARM64 `rwsem` lock-point pointer derivation via callee-saved register walking.
  - Case 12 — SLUB use-after-free (simple variant and misalignment variant where the victim module is wrongly reported).
- `SKILL.md` / `SKILL_CN.md`:
  - "ARM64 / x86_64 Quick Reference" table.
  - "Deriving Lock Pointers from Stack Backtrace" technique.
  - "Three-Layer Memory Leak Diagnostic" workflow (meminfo/slabinfo/buddyinfo + slub_debug + page_owner + kmemleak alternatives).
- `scripts/agent-crash.sh`:
  - `flow-arm64 <vabits> <phys> <voff> <kaslr>` macro: injects ARM64 `-m` parameters and runs triage with the new args.
  - `flow-lockdown` macro: extracts UN tasks and their backtraces, surfaces mutex/rwsem waiter signatures for lock-contention analysis.

### Changed
- `references/debug-tools-guide.md`: SLUB Debug section rewritten with Herbert's practical f/z/p/u/t flag reference and a key limitation note (`slub_debug` cannot pinpoint the corruption culprit the way KASAN can).
- Extended Reference table in `SKILL.md` and `SKILL_CN.md` updated to include the 3 new reference files.
- `CLAUDE.md`: documented ClawHub metadata format (`metadata.openclaw.requires.bins`) to prevent future format regressions.
- New `.agents/rules/*.md` agent rule documentation (16 files covering accessibility, agents, api-design, code-review, coding-rules, coding-style, database, dependency-management, documentation, error-handling, git-workflow, monitoring, naming, performance, security, testing).

## [1.2.3] - 2026-04-11

### Changed
- License switched to MIT No Attribution (MIT-0).
- Copyright holder information revised.

## [1.2.2] - 2026-04-11

### Changed
- Moved `agent-crash.sh` to `scripts/` and updated all references and release packaging.

## [1.2.1] - 2026-04-11

### Changed
- Granted `contents: write` permission to the release workflow so it can publish tag-triggered releases.

## [1.2.0] - 2026-04-11

### Changed
- Release trigger switched to tag push (`on.push.tags: 'v*'`).
- Enabled Node 24 for JavaScript actions via `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24`.

## [1.1.0] - 2026-03-28

### Added
- 5 new crash debugging case studies.
- `references/debug-tools-guide.md`: KASAN, Kprobes, Kmemleak guide.
- `references/advanced-commands.md`: advanced crash commands reference.
- `references/agentic-heuristics.md`: agent debugging heuristics.
- `references/vmcore-format.md`: vmcore file format details.

## [1.0.0] - 2026-03-06

### Added
- Initial release: `SKILL.md` and `SKILL_CN.md` skill definitions.
- `scripts/agent-crash.sh`: agent-safe crash wrapper.
- `references/case-studies.md`: foundational debugging case studies.
- GitHub Issue templates.
- `CLAUDE.md` with project guidance.

[Unreleased]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.8.1...HEAD
[1.8.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.7.1...v1.8.0
[1.7.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.6.1...v1.7.0
[1.6.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.5.4...v1.6.0
[1.5.4]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.5.2...v1.5.4
[1.5.2]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.5.1...v1.5.2
[1.5.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.5...v1.5.0
[1.4.5]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.4...v1.4.5
[1.4.4]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.3...v1.4.4
[1.4.3]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.2...v1.4.3
[1.4.2]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.3.2...v1.4.0
[1.3.2]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.3.1...v1.3.2
[1.3.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.2.3...v1.3.0
[1.2.3]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.2.2...v1.2.3
[1.2.2]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/crazyss/linux-kernel-crash-debug/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/crazyss/linux-kernel-crash-debug/releases/tag/v1.0.0
