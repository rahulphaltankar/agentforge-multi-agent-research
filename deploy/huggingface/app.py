# Hugging Face Space entry point. The app itself lives in the agentforge package.
import runpy

runpy.run_module("agentforge.web.app", run_name="__main__")
