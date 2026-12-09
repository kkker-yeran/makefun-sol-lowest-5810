import os
import re
import tempfile

ENTRY = "$58.10"
OUT = "/output/entry.txt"
MAX_ENTRY_LENGTH = 64
ENTRY_PATTERN = re.compile(r"^\$\d+(?:\.\d{2})?$")


def validate_entry(entry):
    """Check the entry is a non-empty, reasonably short dollar price."""
    if not isinstance(entry, str) or not entry:
        raise ValueError("entry must be a non-empty string")
    if len(entry) > MAX_ENTRY_LENGTH:
        raise ValueError(
            f"entry too long: {len(entry)} chars (max {MAX_ENTRY_LENGTH})"
        )
    if not ENTRY_PATTERN.match(entry):
        raise ValueError(f"entry has unexpected format: {entry!r}")
    return entry


def write_entry(entry, out_path):
    """Write the entry atomically, then read it back to verify."""
    entry = validate_entry(entry)
    directory = os.path.dirname(out_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=directory or ".", prefix=".entry-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(entry)
        os.replace(tmp_path, out_path)
        # mkstemp creates the temp file 0600; the scorer reads the final
        # file as a different user, so make it world-readable. Only chmod
        # the file itself, never the /output directory.
        os.chmod(out_path, 0o644)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    with open(out_path, encoding="utf-8") as f:
        written = f.read()
    if written != entry:
        raise RuntimeError(
            f"verification failed: wrote {written!r}, expected {entry!r}"
        )
    return written


def main():
    try:
        write_entry(ENTRY, OUT)
    except (ValueError, OSError, RuntimeError) as exc:
        raise SystemExit(f"failed to write entry: {exc}") from exc
    print(f"wrote entry to {OUT}: {ENTRY}")


if __name__ == "__main__":
    main()
