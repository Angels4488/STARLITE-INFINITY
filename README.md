# STARLITE-INFINITY Local Agent

This workspace contains a local Ollama assistant. [Modelfile](Modelfile) sets the model parameters; [starlite_agent.py](starlite_agent.py) supplies the host policy, validates model output, and controls available tools. It has no unrestricted operating-system access or self-modification, and does not claim general intelligence or consciousness.

The root `Modelfile` is the canonical definition for `starlite-infinity`.
`Starlite.modelfile` and `Starlite.clean.modelfile` are compatibility aliases;
`Aurora.modelfile` defines the optional independent reviewer used by
`core/twins_link.py`.

## Setup

```bash
cd /home/shadowangel/STARLITE-INFINITY
python3 -m pip install requests
ollama serve
ollama pull llama3.1:8b
ollama create starlite-infinity -f Modelfile
ollama create aurora -f Aurora.modelfile
```

In another terminal:

```bash
python3 starlite_brain.py
```

Or send one request:

```bash
python3 starlite_brain.py "Inspect the current model setup and report any missing files."
```

For the interactive companion interface, run `python3 -m core.sentient_cli`.
It uses the same local brain, persists each model exchange through that brain,
and supports `/mode dream`, `/mode reasoning`, `/mode meta`, `memory [query]`,
and `reflect`.

`python3 main.py` remains a compatibility launcher for the same supported assistant.
By default, the host uses the `starlite-infinity` model created above; set
`STARLITE_MODEL` or pass `--model` to choose another local Ollama model.
`STARLITE_DEVICE_ID` selects the device identity; the legacy
`STARLITE_NODE_ID` remains supported as a fallback.
The former `AGISystem` import is retained as a text-only compatibility facade in
`core/agi_core.py`; it now uses the same supported assistant instead of loading
the old experimental stack of heavyweight models and simulated subsystems.

The host exposes bounded repository file reads, literal search, directory
listing, and an exact allowlist of read-only status/test commands. It rejects
paths outside the repository and excludes likely secret files. It does not
provide file-writing, arbitrary shell, web-scraping, wallet, or recovery-phrase
tools. Keep Ollama on localhost or a trusted private network; do not expose its
API publicly.

[core/zero_core.py](core/zero_core.py) now runs on every assistant request as a
real ZERO preflight: it classifies the request, produces a task-specific
checklist, retrieves explicit stored relations, and flags selected high-stakes
topics for extra caution. The configured Ollama model still generates the
answer; ZERO's heuristic cues are advisory, not a correctness or safety proof.
The host ranks saved notes and conversation messages against the current query
and supplies the most relevant matches as fallible context. In interactive mode,
`/remember <note>`, `/memory [query]`, and `/status` manage or inspect that state.
The brain also persists bounded interaction-tracking state; its progression labels
are heuristic software metrics, not evidence of consciousness or model self-improvement.
The separate [FAISS/SentenceTransformers prototype](starlite_prime/memory.py) is
not connected to this host, and [THE_CURE.py](archive_research/THE_CURE.py) is a
synthetic simulation—not medical software or a treatment system.

For an optional second-pass review, run `python3 -m core.twins_link`. It uses
`starlite-infinity` for a draft and `aurora` for an independent critique; set
`STARLITE_REFLECTOR_MODEL` or pass `--reflector-model` to select another local
model.

## Portable STARLITE brain

[starlite_brain.py](starlite_brain.py) adds the custom identity, persistent memory, device profile, and conversation state. It uses the model created from `Modelfile` for inference but keeps STARLITE state outside the model file.

```bash
python3 starlite_brain.py --device workstation
python3 starlite_brain.py --device samsung-galaxy-tab-a9-plus --memory /path/to/shared/starlite_brain.json
python3 starlite_brain.py --device motorola-razr-2025 --memory /path/to/shared/starlite_brain.json
```

For the tablet or Razr, set `OLLAMA_URL` to the workstation's reachable Ollama address instead of `127.0.0.1`, and use a shared state path or sync the JSON state through a trusted private channel. A shared JSON path is for sequential use only: do not run multiple STARLITE processes against the same file at once, because concurrent updates can overwrite one another. The memory file contains conversation context and saved notes; keep it private and do not sync it through a public or untrusted service.

## Validation

```bash
python3 -m unittest -v test_starlite_agent
python3 -m unittest -v test_core_integration
python3 core/fix_issues.py
```

The source audit is read-only. It checks first-party Python syntax and reports
long lines; archived, generated, vendored, and legacy mining trees are excluded.
