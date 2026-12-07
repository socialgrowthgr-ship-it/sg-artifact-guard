"""Run a synthetic CLI demo in a temporary directory. Publishes nothing."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    cli = Path(__file__).with_name("sg_artifact_guard.py")
    def run(*args, expected=0):
        result = subprocess.run([sys.executable, str(cli), *map(str, args)], capture_output=True, text=True)
        if result.returncode != expected:
            raise RuntimeError(result.stdout + result.stderr)
        return json.loads(result.stdout if expected == 0 else result.stderr)

    with tempfile.TemporaryDirectory(prefix="sg-artifact-guard-demo-") as temporary:
        root = Path(temporary)
        asset = root / "creative.txt"
        asset.write_text("Synthetic campaign creative A\n", encoding="utf-8")
        metadata = root / "metadata.json"
        metadata.write_text(json.dumps({"action": "publish", "destination": "synthetic-demo-account",
                                        "channel": "demo-channel", "caption": "Synthetic demonstration only"}),
                            encoding="utf-8")
        manifest, receipt = root / "manifest.json", root / "receipt.json"
        expires = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        run("freeze", "--root", root, "--metadata", "metadata.json", "--package", "synthetic-demo",
            "--revision", "1", "--out", manifest, "creative.txt")
        run("record", "--root", root, "--manifest", manifest, "--reviewer", "synthetic-demo",
            "--decision", "approve", "--expires-at", expires, "--out", receipt)
        common = ("verify", "--root", root, "--manifest", manifest, "--receipt", receipt)
        valid = run(*common)
        original_asset, original_metadata = asset.read_bytes(), metadata.read_bytes()
        asset.write_text("Synthetic campaign creative B\n", encoding="utf-8")
        asset_error = run(*common, expected=1)
        asset.write_bytes(original_asset)
        metadata.write_text(json.dumps({"action": "publish", "destination": "different-demo-account",
                                        "channel": "demo-channel", "caption": "Synthetic demonstration only"}),
                            encoding="utf-8")
        metadata_error = run(*common, expected=1)
        metadata.write_bytes(original_metadata)
        print(json.dumps({"synthetic_demo": True, "unchanged_package": valid["status"],
                          "changed_asset": asset_error["reason"], "changed_destination": metadata_error["reason"],
                          "network_calls": 0, "published_content": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
