"""Apply one widget's edits to the latest shared checklist."""
import fcntl
import json
import os
from pathlib import Path
import tempfile
import sys


def validated_rows(state):
    if not isinstance(state, dict) or not isinstance(state.get("tasks"), list):
        raise ValueError("Invalid checklist")
    rows = {}
    for i, row in enumerate(state["tasks"]):
        if not isinstance(row, dict) or not isinstance(row.get("text"), str):
            raise ValueError("Invalid task")
        key = row.get("taskId")
        if key is None or key == "":
            key = f"legacy-{i}"
        if not isinstance(key, str) or key in rows:
            raise ValueError("Invalid task ID")
        rows[key] = dict(row, taskId=key)
    return rows


def update(target, request):
    with target.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            raw = target.read_bytes()
        except FileNotFoundError:
            raw = None
        try:
            state = json.loads(raw) if raw is not None else {"tasks": []}
            rows = validated_rows(state)
        except ValueError:
            if not request.get("recover"):
                raise
            state = request["fallback"]
            rows = validated_rows(state)
            # Do not replace the previous backup until recovery is possible.
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as backup:
                backup.write(raw)
            os.replace(backup.name, str(target) + ".bak")

        for edit in request["edits"]:
            key = edit.get("taskId")
            if edit["op"] == "add":
                rows.setdefault(key, dict(taskId=key, text=edit["text"], done=False))
            elif edit["op"] == "remove":
                rows.pop(key, None)
            elif edit["op"] == "set":
                if key in rows:
                    rows[key]["done"] = edit["done"]
            elif edit["op"] == "hue":
                state["seedHue"] = edit["value"]
            else:
                raise ValueError("Unknown task operation")
        state["tasks"] = list(rows.values())
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
            name = Path(tmp.name)
            try:
                tmp.write(json.dumps(state, indent=2).encode())
                tmp.flush()
                os.fsync(tmp.fileno())
                os.replace(name, target)
            finally:
                name.unlink(missing_ok=True)


if __name__ == "__main__":
    update(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()))
