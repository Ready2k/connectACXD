"""Render a private, account-bound speech bot stack for the bootstrap operator."""
import json
import os
from pathlib import Path

from .config import require, spec, validate


def render(target):
    validate(target, stage="laptop")
    _, params = spec(target, "laptop")
    params.update(TargetAccount=target["account"], ConnectRegion=target["region"])
    text = Path("infra/junior/laptop-bot.yaml").read_text()
    for key, value in params.items():
        marker = f"  {key}:\n    Type: String\n"
        require(text.count(marker) == 1, "Bot parameter mismatch")
        text = text.replace(marker, marker + f"    Default: {json.dumps(value)}\n")
    return text


if __name__ == "__main__":
    os.umask(0o077)
    settings = json.loads(Path(".release/target.local.json").read_text())
    Path(".release/laptop-bot.local.yaml").write_text(render(settings))
