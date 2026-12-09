"""Small Refactor, 214 Files, One Line — the entry program.

This module is the entry program for the make.fun "Small Refactor,
214 Files, One Line" bounty. It writes a single commit-message line
to ``entry.txt`` in the output directory handed to it (``/output``
by default).

The output is fully deterministic: the same bytes on every run.
No network, no randomness, no clock reads.
"""

import os
import sys
from dataclasses import dataclass

# The sealed gate allows a line of 1 to 140 characters.
MAX_CHARS = 140

# Fallback output directory when no argument is supplied.
OUT_DIR_DEFAULT = "/output"

# The artifact the judge reads.
OUT_NAME = "entry.txt"

# The entry, stored as ordered segments so the line reads naturally
# in the source without one over-long literal. Each segment carries
# the role it plays in the joke: the understatement, the denial,
# and the cheerful sign-off that admits nothing.
@dataclass(frozen=True)
class Segment:
    """One ordered piece of the entry line, with its comic role."""

    role: str
    text: str


SEGMENTS = (
    Segment("understatement",
            "small refactor: 214 files, +12,408/-11,976 lines,"),
    Segment("denial",
            "zero behavior change (that I'm aware of)"),
    Segment("sign_off",
            "\u2014 CI green, ship it! \U0001f680"),
)


class EntryLine:
    """The entry line as ordered segments plus its rendering."""

    def __init__(self, segments):
        self.segments = tuple(segments)

    def render(self):
        return " ".join(segment.text for segment in self.segments)


def compose_entry():
    """Join the stored segments into the single entry line."""
    return EntryLine(SEGMENTS).render()


def _must_be_text(value):
    if not isinstance(value, str):
        raise ValueError("entry must be text")


def _must_not_be_blank(value):
    if not value.strip():
        raise ValueError("entry must not be only whitespace")


def _must_fit(value):
    if len(value) > MAX_CHARS:
        raise ValueError(
            "entry is %d chars, over the %d cap" % (len(value), MAX_CHARS)
        )


def _must_encode_utf8(value):
    value.encode("utf-8")


def _must_be_one_line(value):
    if "\n" in value or "\r" in value:
        raise ValueError("entry must be a single line")


# Gate name -> check, applied in declaration order.
CHECKS = {
    "is_text": _must_be_text,
    "not_blank": _must_not_be_blank,
    "within_limit": _must_fit,
    "utf8": _must_encode_utf8,
    "one_line": _must_be_one_line,
}


class Gate:
    """Runs every registered check and reports all failures at once."""

    def __init__(self, checks):
        self.checks = checks

    def problems(self, text):
        """Return the list of failures; empty means the text passes."""
        failures = []
        for name, check in self.checks.items():
            try:
                check(text)
            except ValueError as exc:
                failures.append("%s: %s" % (name, exc))
        return failures

    def run(self, text):
        failures = self.problems(text)
        if failures:
            raise ValueError("; ".join(failures))
        return True


def gate_problems(text):
    """The gate failures of `text`, as a list (empty when it passes)."""
    return Gate(CHECKS).problems(text)


class CommitLine:
    """The entry line together with its gate checks."""

    def __init__(self, text):
        self.text = text
        self.gate = Gate(CHECKS)

    def validate(self):
        """Run every registered check; raises ValueError on failure."""
        return self.gate.run(self.text)


def _clear_contents(directory):
    """Remove every file inside `directory`; the folder itself stays.

    The grader mounts the output folder, so deleting the folder
    would break the run — only its contents are cleared.
    """
    os.makedirs(directory, exist_ok=True)
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            os.remove(path)


def _write_text(directory, filename, text):
    """Write `text` to `filename` in `directory` at mode 0644."""
    target = os.path.join(directory, filename)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.chmod(target, 0o644)
    return target


class EntryWriter:
    """Validates a commit line and publishes it to the output folder."""

    def __init__(self, line, out_dir):
        self.line = CommitLine(line)
        self.out_dir = out_dir

    def publish(self):
        problems = gate_problems(self.line.text)
        if problems:
            raise ValueError("; ".join(problems))
        _clear_contents(self.out_dir)
        return _write_text(self.out_dir, OUT_NAME, self.line.text)


def _out_dir_from(argv):
    return argv[1] if len(argv) > 1 else OUT_DIR_DEFAULT


def main(argv):
    entry = compose_entry()
    writer = EntryWriter(entry, _out_dir_from(argv))
    target = writer.publish()
    print("wrote %s (%d chars)" % (target, len(entry)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
