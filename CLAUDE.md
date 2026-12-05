# CLAUDE.md

@AGENTS.md

## Claude Code notes

- The full brief is in `AGENTS.md` (imported above). Follow its data rules strictly.
- The remaining work is listed in `WORKFLOW.md` (phases 1–6). Do one phase per session, then stop and summarise.
- Before writing Panel / hvPlot / HoloViews code you are unsure about, check current docs
  (the Context7 MCP server, if connected: "use context7").
- After any change to `src/` or `app/`: run `python -m pytest -q`. If you changed a view, also start
  `panel serve app/app.py` and confirm the page loads without a traceback in the terminal.
- The student is preparing an oral defense. `docs/defense_notes.md` was removed on purpose; the student
  will ask for defense notes in a different way. Do not recreate it; mention decisions in your summary instead.
