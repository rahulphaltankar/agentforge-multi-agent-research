---
title: AgentForge research
emoji: 🔎
colorFrom: blue
colorTo: indigo
sdk: streamlit
sdk_version: 1.40.0
app_file: app.py
pinned: false
license: mit
short_description: AI research assistant. Bring your own Gemini and Serper keys.
---

# AgentForge research (Hugging Face Space)

Type a research question. Specialist AI agents search the web, check each claim against the sources they find, and write a report with references.

- **Try the demo** first. It needs no keys and uses made-up example data.
- **Run live research** with your own keys: a Gemini API key and a Serper key (free to get; the app links to both).

Your keys are used only for the run you start. They are held in memory, never saved to disk or logs, and the run folder is deleted when it finishes. The Space operator can see keys in memory while a run is active, so use keys you can revoke.

Source code: https://github.com/rahulphaltankar/agentforge-multi-agent-research (MIT licence)
