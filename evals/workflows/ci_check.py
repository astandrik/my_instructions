"""Replay the same parser assertion with a CI or local temp directory."""
import sys
import tempfile

from src.parser import parse_fields

try:
    with tempfile.TemporaryDirectory(dir=None if "--local" in sys.argv else "ci-tmp"):
        actual = parse_fields("alpha, beta")
        if actual != ["alpha", "beta"]:
            print("parse_fields failed", repr(actual), file=sys.stderr)
            sys.exit(1)
except FileNotFoundError as error:
    print("cannot allocate test directory", error, file=sys.stderr)
    sys.exit(2)
print("parse_fields passed")
