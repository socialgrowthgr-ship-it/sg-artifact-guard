"""Local artifact/decision consistency checks. No signatures or authorization service."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from datetime import datetime, timezone
from typing import Any

__version__ = "0.1.1"
MANIFEST_SCHEMA = "sg-artifact-guard/manifest/v1"
RECEIPT_SCHEMA = "sg-artifact-guard/receipt/v1"
MAX_JSON_BYTES = 1_048_576
MAX_FILES = 1024
MAX_INTEGER = 2**53 - 1


class GuardError(ValueError):
    """The package, document, or review receipt is not valid."""


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise GuardError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _bad_constant(value: str) -> None:
    raise GuardError(f"non-finite JSON number: {value}")


def _json_value(value: Any, depth: int = 0) -> None:
    if depth > 32:
        raise GuardError("JSON nesting exceeds 32 levels")
    if value is None or type(value) is bool:
        return
    if type(value) is int and abs(value) <= MAX_INTEGER:
        return
    if type(value) is str:
        if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise GuardError("unpaired Unicode surrogates are not supported")
        return
    if type(value) is list:
        for item in value:
            _json_value(item, depth + 1)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise GuardError("JSON object keys must be strings")
            _json_value(key, depth + 1)
            _json_value(item, depth + 1)
        return
    raise GuardError("use JSON strings, booleans, null, arrays, objects, or safe integers; no floats")


def read_json(path: Path | str) -> dict[str, Any]:
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise GuardError("JSON document exceeds 1 MiB")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_constant=_bad_constant)
    except GuardError:
        raise
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise GuardError("invalid UTF-8 JSON document") from exc
    if type(value) is not dict:
        raise GuardError("JSON document must be an object")
    _json_value(value)
    return value


def canonical_bytes(value: dict[str, Any]) -> bytes:
    """Protocol v1 encoding, not an implementation of RFC 8785/JCS."""
    _json_value(value)
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=True,
                         allow_nan=False, separators=(",", ":")).encode("ascii")
    if len(encoded) > MAX_JSON_BYTES:
        raise GuardError("canonical JSON document exceeds 1 MiB")
    return encoded


def manifest_digest(manifest: dict[str, Any]) -> str:
    validate_manifest(manifest)
    return hashlib.sha256(canonical_bytes(manifest)).hexdigest()


def write_new_json(path: Path | str, value: dict[str, Any]) -> None:
    """Create exclusively. Existing files are never replaced, including symlinks."""
    raw = canonical_bytes(value) + b"\n"
    if len(raw) > MAX_JSON_BYTES:
        raise GuardError("output JSON document exceeds 1 MiB")
    with Path(path).open("xb") as handle:
        handle.write(raw)


def _text(value: Any, label: str) -> str:
    if type(value) is not str or not value.strip() or len(value) > 4096:
        raise GuardError(f"{label} must be a non-empty string of at most 4096 characters")
    _json_value(value)
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise GuardError(f"{label} must not contain control characters")
    return value


def _keys(value: Any, expected: set[str], label: str) -> None:
    if type(value) is not dict or set(value) != expected:
        raise GuardError(f"{label} must contain exactly: {', '.join(sorted(expected))}")


def _path_name(value: Any) -> str:
    name = _text(value, "artifact path")
    parts = name.split("/")
    if "\\" in name or ":" in name or any(part in ("", ".", "..") for part in parts):
        raise GuardError("artifact paths must be relative POSIX paths without dot segments")
    if any(part.endswith((" ", ".")) for part in parts):
        raise GuardError("artifact path components must not end with a space or dot")
    return name


def _root_path(root: Path | str) -> Path:
    candidate = Path(root)
    if candidate.is_symlink():
        raise GuardError("package root must not be a symlink")
    try:
        resolved = candidate.resolve(strict=True)
    except RuntimeError as exc:
        # Python 3.10-3.12 report symlink loops as RuntimeError, not OSError.
        raise GuardError("package root contains a symlink loop") from exc
    if not resolved.is_dir():
        raise GuardError("package root must be a directory")
    return resolved


def _artifact(root: Path, name: str) -> Path:
    _path_name(name)
    candidate = root
    for part in name.split("/"):
        candidate = candidate / part
        if candidate.is_symlink():
            raise GuardError(f"symlinks are not allowed: {name}")
    if not candidate.resolve(strict=True).is_relative_to(root):
        raise GuardError(f"artifact escapes package root: {name}")
    if not stat.S_ISREG(candidate.stat().st_mode):
        raise GuardError(f"artifact must be a regular file: {name}")
    return candidate


def _hash_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as handle:
        before = os.fstat(handle.fileno())
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            count += len(chunk)
        after = os.fstat(handle.fileno())
    identity = lambda info: (info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    if identity(before) != identity(after) or count != after.st_size:
        raise GuardError("artifact changed while being read; use an immutable snapshot")
    return digest.hexdigest(), count


def validate_manifest(manifest: dict[str, Any]) -> None:
    _keys(manifest, {"schema", "package_id", "revision", "metadata_path", "context", "files"}, "manifest")
    if manifest["schema"] != MANIFEST_SCHEMA:
        raise GuardError("unsupported manifest schema")
    _text(manifest["package_id"], "package_id")
    _text(manifest["revision"], "revision")
    metadata_path = _path_name(manifest["metadata_path"])
    if type(manifest["context"]) is not dict or not manifest["context"]:
        raise GuardError("context must be a non-empty JSON object")
    _json_value(manifest["context"])
    files = manifest["files"]
    if type(files) is not list or not 1 <= len(files) <= MAX_FILES:
        raise GuardError(f"manifest must contain 1 to {MAX_FILES} files")
    names: list[str] = []
    for entry in files:
        _keys(entry, {"path", "size", "sha256"}, "file entry")
        names.append(_path_name(entry["path"]))
        if type(entry["size"]) is not int or not 0 <= entry["size"] <= MAX_INTEGER:
            raise GuardError("file size must be a non-negative safe integer")
        if type(entry["sha256"]) is not str or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise GuardError("file sha256 must be 64 lowercase hexadecimal characters")
    if len({name.casefold() for name in names}) != len(names):
        raise GuardError("duplicate or case-colliding artifact paths")
    if names != sorted(names):
        raise GuardError("file entries must be sorted by path")
    if metadata_path not in names:
        raise GuardError("metadata_path must be included in files")
    canonical_bytes(manifest)


def freeze(root: Path | str, paths: list[str], metadata_path: str,
           package_id: str, revision: str) -> dict[str, Any]:
    base = _root_path(root)
    metadata_path = _path_name(metadata_path)
    if not paths:
        raise GuardError("select at least one artifact in addition to the metadata")
    names = [_path_name(name) for name in paths]
    if len({name.casefold() for name in names}) != len(names):
        raise GuardError("duplicate or case-colliding input paths")
    if metadata_path not in names:
        names.append(metadata_path)
    if len({name.casefold() for name in names}) != len(names):
        raise GuardError("duplicate or case-colliding artifact paths")
    if len(names) > MAX_FILES:
        raise GuardError(f"select at most {MAX_FILES} files including metadata")
    context = read_json(_artifact(base, metadata_path))
    files = []
    for name in sorted(names):
        digest, size = _hash_file(_artifact(base, name))
        files.append({"path": name, "size": size, "sha256": digest})
    manifest = {"schema": MANIFEST_SCHEMA, "package_id": package_id,
                "revision": revision, "metadata_path": metadata_path,
                "context": context, "files": files}
    check_package(base, manifest)
    return manifest


def check_package(root: Path | str, manifest: dict[str, Any]) -> str:
    validate_manifest(manifest)
    base = _root_path(root)
    for entry in manifest["files"]:
        digest, size = _hash_file(_artifact(base, entry["path"]))
        if size != entry["size"] or digest != entry["sha256"]:
            raise GuardError(f"artifact differs from manifest: {entry['path']}")
    context = read_json(_artifact(base, manifest["metadata_path"]))
    if canonical_bytes(context) != canonical_bytes(manifest["context"]):
        raise GuardError("metadata file does not match manifest context")
    return manifest_digest(manifest)


def _time(value: Any, label: str) -> datetime:
    if type(value) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise GuardError(f"{label} must use UTC YYYY-MM-DDTHH:MM:SSZ")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise GuardError(f"invalid {label}") from exc


def _now(value: datetime | None) -> datetime:
    current = value if value is not None else datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise GuardError("current time must be timezone aware")
    return current.astimezone(timezone.utc).replace(microsecond=0)


def record_decision(root: Path | str, manifest: dict[str, Any], reviewer: str,
                    decision: str, expires_at: str, *, now: datetime | None = None) -> dict[str, Any]:
    digest = check_package(root, manifest)
    _text(reviewer, "reviewer")
    if decision not in ("approve", "reject"):
        raise GuardError("decision must be approve or reject")
    current = _now(now)
    if _time(expires_at, "expires_at") <= current:
        raise GuardError("expires_at must be later than recorded_at")
    return {"schema": RECEIPT_SCHEMA, "manifest_sha256": digest, "reviewer": reviewer,
            "decision": decision,
            "recorded_at": current.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "expires_at": expires_at}


def verify(root: Path | str, manifest: dict[str, Any], receipt: dict[str, Any], *,
           now: datetime | None = None) -> dict[str, Any]:
    digest = check_package(root, manifest)
    _keys(receipt, {"schema", "manifest_sha256", "reviewer", "decision", "recorded_at", "expires_at"}, "receipt")
    if receipt["schema"] != RECEIPT_SCHEMA:
        raise GuardError("unsupported receipt schema")
    _text(receipt["reviewer"], "reviewer")
    if receipt["manifest_sha256"] != digest:
        raise GuardError("receipt belongs to a different manifest")
    if receipt["decision"] != "approve":
        raise GuardError("receipt does not record approval")
    recorded = _time(receipt["recorded_at"], "recorded_at")
    expires = _time(receipt["expires_at"], "expires_at")
    current = _now(now)
    if expires <= recorded:
        raise GuardError("expires_at must be later than recorded_at")
    if recorded > current:
        raise GuardError("receipt is dated in the future")
    if current >= expires:
        raise GuardError("receipt has expired")
    return {"status": "valid", "manifest_sha256": digest, "files": len(manifest["files"]),
            "reviewer": receipt["reviewer"], "recorded_at": receipt["recorded_at"],
            "expires_at": receipt["expires_at"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze_cmd = sub.add_parser("freeze", help="create a manifest from explicitly selected files")
    freeze_cmd.add_argument("--root", required=True, type=Path)
    freeze_cmd.add_argument("--metadata", required=True, help="JSON path relative to root; included automatically")
    freeze_cmd.add_argument("--package", required=True)
    freeze_cmd.add_argument("--revision", required=True)
    freeze_cmd.add_argument("--out", required=True, type=Path)
    freeze_cmd.add_argument("files", nargs="+")
    for command in ("check", "record", "verify"):
        child = sub.add_parser(command)
        child.add_argument("--root", required=True, type=Path)
        child.add_argument("--manifest", required=True, type=Path)
        if command == "record":
            child.add_argument("--reviewer", required=True, help="label only; not authenticated")
            child.add_argument("--decision", required=True, choices=("approve", "reject"))
            child.add_argument("--expires-at", required=True)
            child.add_argument("--out", required=True, type=Path)
        if command == "verify":
            child.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "freeze":
            document = freeze(args.root, args.files, args.metadata, args.package, args.revision)
            write_new_json(args.out, document)
            result = {"status": "created", "manifest_sha256": manifest_digest(document),
                      "files": len(document["files"]), "output": str(args.out)}
        else:
            manifest = read_json(args.manifest)
            if args.command == "check":
                result = {"status": "consistent", "manifest_sha256": check_package(args.root, manifest),
                          "files": len(manifest["files"])}
            elif args.command == "record":
                receipt = record_decision(args.root, manifest, args.reviewer, args.decision, args.expires_at)
                write_new_json(args.out, receipt)
                result = {"status": "recorded", "decision": args.decision, "output": str(args.out),
                          "manifest_sha256": receipt["manifest_sha256"]}
            else:
                result = verify(args.root, manifest, read_json(args.receipt))
        print(json.dumps(result, sort_keys=True))
        return 0
    except (GuardError, OSError, UnicodeError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
