"""Add an optional OpenRouter profile without changing the default provider."""
from pathlib import Path
import tomllib

path = Path.home() / ".codex" / "config.toml"
original = path.read_text() if path.exists() else ""
config = tomllib.loads(original)
if "openrouter" in config.get("model_providers", {}) or "openrouter-free" in config.get("profiles", {}):
    raise SystemExit("Existing OpenRouter configuration found; no changes made")
addition = '''
[model_providers.openrouter]
name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
wire_api = "responses"

[model_providers.openrouter.auth]
command = "sh"
args = ["-c", "printf %s \\\"$OPENROUTER_API_KEY\\\""]

[profiles.openrouter-free]
model = "openrouter/free"
model_provider = "openrouter"
model_reasoning_effort = "medium"
'''
updated = original.rstrip() + "\n" + addition
tomllib.loads(updated)
path.write_text(updated)
print("Added optional openrouter-free profile")
