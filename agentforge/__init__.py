"""AgentForge: an extensible multi-agent research application built with CrewAI."""

import os

# CrewAI otherwise prompts "View trace? [y/N]" and waits for input at the end of each Flow.
# AgentForge keeps traces local and off unless the user enables them in their environment.
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

__version__ = "0.1.0"
