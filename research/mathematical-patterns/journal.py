"""Single-writer JSONL checkpoints. Only a torn final record may be discarded."""
import json


def rows(path):
    if path.exists():
        with path.open("rb+") as f:
            while line := f.readline():
                if not line.endswith(b"\n"):
                    f.truncate(f.tell()-len(line))
                    break
                yield json.loads(line)
