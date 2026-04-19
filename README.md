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
  --title       "doc-triage-$(date +%F)"
```

What it does:

1. Uploads every `--files` path via `ant beta:files upload`.
2. Creates a session with `--agent` / `--environment`, mounting each uploaded file as a session resource.
3. Sends a `user.define_outcome` event with the `--outcome` description and the contents of `--rubric` as the rubric text.
4. Polls the session status every `--poll-interval` seconds (default 5) until it reaches `idle`, or fails, or hits `--timeout` (default 1800s).
5. Lists the files scoped to the session, filters out the inputs you uploaded, and downloads every new artifact into `--output-dir/`.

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

## Limitations

- Polling uses `ant beta:sessions retrieve` in a loop; `ant beta:sessions:events stream` would be fewer API calls but needs more plumbing.
- "Idle" is treated as success. If your agent can legitimately pause and wait for user input, the wrapper will download artifacts and exit anyway.
- `agent-create` / `env-create` expose only the common flags. Use raw `ant` for the long tail.

## License

MIT
