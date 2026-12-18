# Linux Kernel Crash Debug Skill

[中文文档](README_CN.md)

**Linux Kernel Crash Debug Skill** guides evidence-first Linux kernel crash analysis using the crash utility, with workflows, reference material, and an offline analysis wrapper for agents.

> [!TIP]
> **v1.8.1 highlight · Install one skill and investigate crashes with parallel subagents**
>
> When the host allows delegation, the main agent can assign the fault site, log timeline, task dependencies and memory objects to separate subagents, then cross-check their findings. No extra roles are required. If delegation is unavailable, the main agent runs the checks sequentially.
>
> Before delegation, v1.8.1 checks whether the host shares conversation history or attachments. Live tracing and kdump setup are reserved for human operators.
>
> [See the example and platform guide](#parallel-investigation-with-the-skill-alone) · [Open an issue](https://github.com/crazyss/linux-kernel-crash-debug/issues/new/choose) · [Submit a fix](https://github.com/crazyss/linux-kernel-crash-debug/compare)

This skill was first published for OpenClaw via [ClawHub](https://clawhub.ai/crazyss/skills/linux-kernel-crash-debug), which remains its primary release channel. GitHub Releases and `npx skills` provide additional installation options.

If the skill helps you, [star it on GitHub](https://github.com/crazyss/linux-kernel-crash-debug).

## Features

- **Quick Start Guide**: Essential commands and debugging workflow
- **Evidence-First Triage**: Artifact validation, failure timeline, competing hypotheses, and confidence reporting
- **Complete Command Reference**: All crash utility commands with examples
- **Advanced Techniques**: Memory analysis, linked list traversal, address translation
- **Production Detection**: pstore/ramoops, watchdogs, KFENCE, KCSAN, and drgn automation
- **Targeted Evidence Playbooks**: KMSAN origins, DMA mapping checks, per-task fault injection, conditional trace capture, and RCU stall comparison ([recipes](skills/linux-kernel-crash-debug/references/debug-tools-guide.md#8-targeted-playbooks-close-a-specific-evidence-gap), [RCU](skills/linux-kernel-crash-debug/references/evidence-first-workflow.md#521-rcu-stalls-compare-the-same-grace-period))
- **Architecture Notes**: Separate x86_64 and ARM64 guides (fault decoding, registers, stacks, argument recovery), loaded only when the dump's `MACHINE` matches
- **Real-world Cases**: Kernel BUG, deadlock, OOM, NULL pointer, stack overflow
- **vmcore Knowledge**: ELF format, VMCOREINFO, dump file types

## Installation

### OpenClaw via ClawHub

```bash
clawhub install linux-kernel-crash-debug
```

### `npx skills` for Codex, Claude Code, and other agents

Run this from the project where you want to use the skill. Select your agent
if prompted. [View on skills.sh](https://www.skills.sh/crazyss/linux-kernel-crash-debug/linux-kernel-crash-debug)

```bash
npx skills@1.9.0 add crazyss/linux-kernel-crash-debug --skill linux-kernel-crash-debug
```

To select an agent explicitly, append `-a codex`, `-a claude-code`,
`-a antigravity-cli`, `-a cursor`, or `-a gemini-cli`. Repeat `-a` for multiple
agents. Add `-g` for a user-level installation. The pinned installer requires
Node.js 22.20.0 or later. Runtime analysis needs a Linux shell with `crash`,
Bash, GNU coreutils, and access to the offline dump and matching `vmlinux`.
[Skills CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

### Manual installation

For OpenClaw, download `linux-kernel-crash-debug.skill` from the project's
release page. In the download directory, replace `v1.8.1` with the exact tag
you selected. Use `gh` and `sha256sum` to check the file against the SHA-256
digest recorded by GitHub for that release asset.
[GitHub Releases](https://github.com/crazyss/linux-kernel-crash-debug/releases)

```bash
(
  set -euo pipefail
  tag=v1.8.1
  asset=linux-kernel-crash-debug.skill
  digest=$(gh api "repos/crazyss/linux-kernel-crash-debug/releases/tags/$tag" \
    --jq '.assets[] | select(.name == "linux-kernel-crash-debug.skill") | .digest // empty')
  if [[ ! $digest =~ ^sha256:[0-9a-f]{64}$ ]]; then
    printf 'No SHA-256 digest found for %s in %s\n' "$asset" "$tag" >&2
    exit 1
  fi
  printf '%s  %s\n' "${digest#sha256:}" "$asset" | sha256sum --check --strict
)
```

Extract the archive into a new `linux-kernel-crash-debug` folder only after
the check prints `linux-kernel-crash-debug.skill: OK`. For other agents,
copy the complete portable skill directory from a reviewed Git revision. Put
that folder inside the selected skills directory with `SKILL.md` directly
alongside `scripts/` and `references/`.
[Portable skill directory](skills/linux-kernel-crash-debug/)

| Agent | Project skills directory | Personal skills directory |
| --- | --- | --- |
| Codex, Cursor, Gemini CLI | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Google Antigravity CLI (`agy`) | `.agents/skills/` | `~/.gemini/config/skills/` |
| Qoder CLI / IDE | `.qoder/skills/` | `~/.qoder/skills/` |
| OpenClaw | `<workspace>/skills/` | `~/.openclaw/skills/` |

### Parallel investigation with the skill alone

Install the complete skill in your host's skills directory. In a session that supports delegation, try this request.

> Use linux-kernel-crash-debug to investigate this dump. Launch subagents to check the fault site, timeline and wait dependencies in parallel. Verify their findings and finish locally if delegation is unavailable.

The [parallel evidence guide](skills/linux-kernel-crash-debug/references/parallel-analysis.md) covers OpenClaw, Codex, Claude Code, Antigravity and Qoder. The parent builds temporary tasks from the installed skill. Children normally receive only sanitized excerpts. When the host lacks delegation or permission, the parent runs the checks sequentially. Installing the skill grants no additional permissions and creates no persistent roles.

The [Qoder role template](.qoder/agents/crash-evidence-collector.md) is optional for users who want a named collector.

## Quick Start

The session below is human reference. Agents use `scripts/agent-crash.sh` on
offline regular files and follow the safety contract in [SKILL.md](skills/linux-kernel-crash-debug/SKILL.md).

```bash
# Start crash session
crash vmlinux vmcore

# Basic debugging flow
crash> sys              # Check panic reason
crash> log              # View kernel log
crash> bt               # Backtrace
crash> struct <type>    # Inspect data structures
crash> kmem <addr>      # Memory analysis
```

## Skill source

The [skill directory](skills/linux-kernel-crash-debug/) contains `SKILL.md`,
`SKILL_CN.md`, `scripts/`, and `references/`. `SKILL.md` is a small entry point
that routes to `references/` on demand; architecture notes live in
`references/arch/`. English files are what agents load, and `SKILL_CN.md` plus
`references/zh/` are Chinese reading copies kept aligned by a CI test. Both
release archives are built from this directory. The packaged entry points include OpenClaw's Linux and
`crash` requirements.

## Usage

Use this skill for Linux kernel debugging tasks such as:
- kernel crash / kernel panic
- vmcore analysis
- crash utility
- kernel oops debugging

## Learning from kernel mailing lists

The [86-case Lore index](.github/research/kernel-lore-crash-cases.zh-CN.md) and [diagnostic review](.github/research/kernel-lore-project-review.zh-CN.md) are repository-only reading in Chinese. The installed skill includes [Cases 17–20](skills/linux-kernel-crash-debug/references/case-studies.md#case-17-nfsv4-slot-lifetime-across-unmount) on NFSv4 object lifetime, a RAID5 wait cycle, ARM64 register evidence and an SRP fix that was reverted.

## Contributing

If a subagent fails to start, an analysis misses key evidence or you encounter another problem, we'd like to hear about it.

- **Report a problem** — [Open an issue](https://github.com/crazyss/linux-kernel-crash-debug/issues/new/choose) with the host and skill versions, steps to reproduce, expected behavior and actual result.
- **Contribute an improvement** — [Open a pull request](https://github.com/crazyss/linux-kernel-crash-debug/compare) for prompts, platform support, scripts or documentation. See the [contributing guide](CONTRIBUTING.md).
- **Share a patch** — Post a minimal sanitized diff or a public patch link in the [relevant issue](https://github.com/crazyss/linux-kernel-crash-debug/issues). Include the affected versions and how you verified the fix.

Remove hostnames, private paths and credentials before posting. Never upload raw `vmcore` files or unsanitized logs.

## Resources

- [Crash Utility Whitepaper](https://crash-utility.github.io/crash_whitepaper.html)
- [Crash Utility Documentation](https://crash-utility.github.io/)
- [Crash Help Pages](https://crash-utility.github.io/help_pages/)

## Acknowledgements

The code repository `.agents/rules` is derived from [awesome-claude-code-toolkit](https://github.com/rohitg00/awesome-claude-code-toolkit).

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

Made with passion for kernel debugging
