---
name: Pre-Commit Leak Review & PR_READY Gate
description: Review staged git changes for local-machine details, secrets, immediate security hygiene, and assemble the PR_READY handoff packet before commit or PR submission.
---

# Pre-Commit Leak Review & PR_READY Gate

Use this skill before commit, push, or PR handoff to enforce:
1. **Leak & Immediate Security Hygiene** (no local-PC details, secrets, or unsafe sinks in the diff).
2. **PR_READY Packet Standard** (the terminal coding goal: a small, verified, reviewable PR packet).

## 1. Review Target Order

Inspect targets in this order:

1. `git diff --cached`
2. `git diff` only if the user explicitly asks for unstaged review too, or if nothing is staged and the user clearly means the whole working tree
3. Newly added files included by the diff, especially tests, fixtures, snapshots, generated files, and copied config files

If `git diff --cached` is empty, say that explicitly before widening scope.

## 2. What To Look For (Leaks & Immediate Security Hygiene)

Prioritize disclosure and immediate security risks that commonly slip into commits:

- **Local-machine details**: Absolute local paths such as `/Users/...`, `C:\\Users\\...`, home-directory expansions, temp paths, editor state files, and machine-specific cache locations
- **Personal identifiers**: Usernames, personal email addresses, hostnames, Wi-Fi names, device names, or internal employee handles
- **Credentials and secret material**: API keys, tokens, passwords, private keys, cookies, bearer headers, DSNs, or `.env` contents
- **Internal-only infrastructure**: Private URLs, VPN-only hosts, localhost assumptions that reveal developer setup, bucket names, account IDs, database names, or undocumented service endpoints
- **Proprietary or non-public data**: Customer data, incident details, screenshots, logs, internal ticket links, roadmap notes, or copied production values
- **Test artifacts**: Snapshots, fixtures, command output, or failure logs that accidentally embed real values
- **Immediate security regressions (即時セキュリティ対策)**: Debug/auth bypass flags left enabled, `shell=True` or unvalidated command/SQL/path sinks, fail-open permission checks, or sensitive values written to logs

## 3. Investigation Method

Use both structured review and pattern search:

1. Read the staged diff directly.
2. Search the staged diff for high-signal leak and security patterns such as:
   - absolute paths (`/Users/`, `C:\Users\`, `/home/`)
   - usernames and email addresses
   - `secret`, `token`, `password`, `passwd`, `apikey`, `api_key`, `Authorization`, `Bearer`
   - `BEGIN ... PRIVATE KEY`
   - private hostnames, `localhost`, `127.0.0.1`, internal domains, cloud account identifiers
   - dangerous sinks (`shell=True`, raw SQL f-strings/concatenation, `eval(`, `pickle.loads(`)
3. Inspect any matching files in context to determine whether the value is a real disclosure/risk, a placeholder, or an acceptable example.
4. For generated or copied files, check whether the sensitive value appears only once or is repeated across the artifact.

Do not rely on pattern matches alone. Confirm whether a hit is actually sensitive or unsafe before reporting it.

## 4. PR_READY パケット規範 (PR_READY Packet Standard)

Coding tasks terminate at **`PR_READY`** — a self-contained, human-reviewable packet proving the slice is safe to open as a PR (and ready for PR review feedback loops if changes are requested):

- **Small-Slice Discipline**: Confirm the diff addresses a single cohesive slice without unrelated edits.
- **Exact Evidence Only**: Every test, sync check, or command result cited in the packet must be directly observed after the final edit.
- **PR Review Feedback Loop**: If a subsequent PR review requests changes, route fixes back through `INVESTIGATION` / `TRACER_BULLET` / `TEST_FIRST` and re-issue an updated `PR_READY` packet.

### PR_READY Packet Template

```markdown
## PR_READY Packet
- **Slice Summary**: [What changed and why; explicit non-goals]
- **Surface Contract & Compatibility**: [Unchanged | Compatible addition | Breaking (ADR ref)]
- **Verification Evidence**:
  - `[exact command]`: [exact observed result / exit code]
- **Fresh-Context Review**: [PASS | CONDITIONAL (notes)]
- **Leak & Security Gate**: [PASS | BLOCKED] (Reviewed scope: [staged diff only | staged + unstaged])
- **Residual Risks & Rollback**:
  - [short note on blind spots, binary/generated artifacts, or rollback steps]
```

## 5. Standalone Leak-Review Output Template

When invoked solely for a quick leak check (without full PR handoff), use:

```markdown
[Findings or "No leak-risk findings in reviewed scope."]

Reviewed scope: [staged diff only | staged + unstaged]

Residual risks:
- [short note]
```
