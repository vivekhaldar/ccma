# ccma

A thin CLI wrapper around [`ant`](https://platform.claude.com/docs/en/managed-agents/overview) that runs a Claude Managed Agent session end-to-end: upload input files, mount them in the session, send an outcome + rubric, poll until the agent finishes, and download the artifacts it produced.

`ant` already exposes every primitive you need, but there's no single command that drives the full loop. `ccma run` fills that gap.

## Install

```bash
# 1. Install the official Anthropic CLI
brew install anthropics/tap/ant

# 2. If macOS quarantines the binary:
xattr -cr "$(brew --prefix)/bin/ant"

# 3. Install uv (to run the ccma script); skip if already installed
brew install uv

# 4. Clone this repo and put ccma on your PATH
git clone https://github.com/<you>/ccma.git
cd ccma
chmod +x ccma
# optional: symlink into a bin dir
ln -s "$PWD/ccma" /usr/local/bin/ccma
```

The `ccma` script uses a [PEP 723](https://peps.python.org/pep-0723/) inline-metadata shebang (`#!/usr/bin/env -S uv run --script`), so `uv` handles the Python runtime for you.

## Auth

`ant` reads `ANTHROPIC_API_KEY`. Claude Code's OAuth session is *not* reused — you need a dedicated API key from the platform.

```bash
# Create a key at https://platform.claude.com/settings/keys
export ANTHROPIC_API_KEY="sk-ant-api03-..."
```

## Usage

### `ccma run` — drive a full session

```bash
ccma run \
  --agent       ag_01ABC...             \
  --environment env_01XYZ...            \
  --files       ./inputs/*.md ./data.csv \
  --rubric      ./rubric.md             \
  --outcome     "Summarize each doc and score against the rubric" \
  --output-dir  ./results/              \
  --title       "doc-triage-$(date +%F)" \
  --mode        outcome   # or: message
```

What it does:

1. Uploads every `--files` path via the Files API (uses `curl` directly — see "ant quirks" below).
2. Creates a session with `--agent` / `--environment`, mounting each uploaded file at `/mnt/session/uploads/<original_basename>` so the agent sees real filenames.
3. Kicks the agent:
   - `--mode outcome` (default): sends a `user.define_outcome` event with the `--outcome` description and the contents of `--rubric` as the rubric text. The platform grader evaluates each iteration against the rubric and loops until it is satisfied (or hits `max_iterations`).
   - `--mode message`: sends a plain `user.message` with the outcome + rubric inline. No grader — the agent self-stops when it decides it's done. Use this if your account is not allowlisted for the Outcomes research preview.
4. Polls the session until it reaches a terminal state:
   - outcome mode: an `outcome_evaluations[*].result` lands on `satisfied` / `max_iterations_reached` / `failed` / `interrupted`.
   - message mode: the session status transitions `running` → `idle`.
5. Lists the files scoped to the session, keeps only `downloadable: true` entries (excludes the mounted input copies), and downloads each new artifact into `--output-dir/`.

### Outcomes vs. plain messages

The `user.define_outcome` + rubric grader is a [research preview feature](https://platform.claude.com/docs/en/managed-agents/define-outcomes). If your key isn't allowlisted, the API will reject the event — [request access](https://claude.com/form/claude-managed-agents), then use `--mode outcome`. Until then, `--mode message` gives you the same shape of session (files in, artifacts out), just without a separate grader scoring the result.

### Convenience helpers

Both are thin passthroughs to `ant` for the things you commonly want before running a session:

```bash
ccma agent-create --name "triage-bot" --model claude-opus-4-6 --system-file ./system.md
ccma env-create   --name "sandbox"    --config '{"type":"cloud"}'
```

For anything fancier (tools, skills, MCP servers, vault credentials) use `ant beta:agents create` / `ant beta:environments create` directly — this wrapper is not trying to mirror every flag.

## Rubric file

The `--rubric` flag takes a path to a plain text/markdown file. Whatever's in it goes verbatim into the outcome event's rubric:

```markdown
# Acceptance criteria

- Each summary is <= 200 words
- Every summary cites the source filename
- Output a final `report.md` with a ranked table
```

## Tests

```bash
uv run --with pytest python -m pytest tests/ -q
```

Tests only cover the pure helpers and argparse — the API-touching paths are exercised by actually running against Managed Agents.

## ant quirks worked around here

Empirically, `ant` 1.2.1 has two behaviors that this wrapper papers over:

- **`ant beta:files upload` sends the file with `Content-Type: application/json` instead of raw bytes**, which the Files API rejects with a 400 `invalid_request_error`. The wrapper uses `curl` for the upload step only.
- **Beta headers are not auto-populated** for `beta:*` subcommands — you have to pass `--beta` explicitly. The wrapper attaches the full set (`managed-agents-2026-04-01`, `managed-agents-2026-04-01-research-preview`, `agent-api-2026-03-01`, `files-api-2025-04-14`) to every call.
- **`--format json` on list endpoints emits JSONL**, not a single JSON document. The wrapper uses `--format raw` for `files list` so it can parse `{"data":[...]}`.

## Limitations

- Polling uses `ant beta:sessions retrieve` in a loop; `ant beta:sessions:events stream` would be fewer API calls but needs more plumbing.
- `agent-create` / `env-create` expose only the common flags. Use raw `ant` for the long tail (tool configs, MCP servers, vault credentials, custom networking, etc.).
- No resume / reconnect: if the wrapper is interrupted after session creation, the session keeps running remotely but the wrapper forgets its id. Re-run `ant beta:sessions list` to find it.

## License

MIT
