"""Empty-state banner and help text."""

from __future__ import annotations

import subprocess
from pathlib import Path

from textual import events
from textual.content import Content
from textual.widgets import Static

from architect import __version__

# The OSGuild mark on its module grid: a ring (R) with empty corners.
RING = (
    ".RR.",
    "R..R",
    "R..R",
    ".RR.",
)
MODULE_PX = 3  # pixels per module side
STEP_PX = 2  # the step's squares are smaller than a module, inset like the mark
RING_COLOR = "$primary"
STEP_COLOR = "#b9e8c8"  # the mark's light green: the one brand colour in the UI


def _mark_pixels() -> list[list[str | None]]:
    size = MODULE_PX * len(RING)
    pixels: list[list[str | None]] = [[None] * size for _ in range(size)]
    for my, row in enumerate(RING):
        for mx, module in enumerate(row):
            if module == "R":
                for y in range(my * MODULE_PX, (my + 1) * MODULE_PX):
                    for x in range(mx * MODULE_PX, (mx + 1) * MODULE_PX):
                        pixels[y][x] = RING_COLOR
    # Step: two squares meeting corner to corner in the middle of the ring.
    inner = MODULE_PX  # first pixel inside the ring
    middle = 2 * MODULE_PX
    for top_left in (middle - STEP_PX, middle):
        for y in range(top_left, top_left + STEP_PX):
            for x in range(top_left, top_left + STEP_PX):
                pixels[y][x] = STEP_COLOR
    assert pixels[inner][inner] is None  # the step stays clear of the ring
    return pixels


def _half_blocks(pixels: list[list[str | None]]) -> tuple[str, ...]:
    """Two pixel rows per text line: a pixel is one cell wide and half a cell tall (square)."""
    lines = []
    for y in range(0, len(pixels), 2):
        cells = []
        for top, bottom in zip(pixels[y], pixels[y + 1], strict=True):
            if top is None and bottom is None:
                cells.append(" ")
            elif top == bottom:
                cells.append(f"[{top}]█[/]")
            elif bottom is None:
                cells.append(f"[{top}]▀[/]")
            elif top is None:
                cells.append(f"[{bottom}]▄[/]")
            else:
                cells.append(f"[{top} on {bottom}]▀[/]")
        lines.append("".join(cells))
    return tuple(lines)


LOGO = _half_blocks(_mark_pixels())

HELP_TEXT = """\
Keys
  Enter                 send
  Shift+Enter / Ctrl+J  new line (Shift+Enter needs a terminal that reports it)
  /                     open the command menu (Tab / Shift+Tab to move, Enter to run)
  Tab                   complete @file
  Esc                   cancel the current response, or close a menu
  Ctrl+B                toggle the file tree
  Ctrl+L                new chat
  Ctrl+P                command palette (themes, …)
  Ctrl+C twice / Ctrl+Q quit

Commands
  /model [name]         choose a model, or set one directly
  /new  /clear          start a new chat
  /files                show or hide the file tree
  /help                 show this help
  /quit                 quit

Files
  @path                 attach a file to your message (pick one in the tree to insert it)
  Gitignored files and secrets (.env, keys, credentials) are never sent to the model."""


def git_branch(root: Path) -> str:
    """`main`, `main*` when there are uncommitted changes, or "" outside a repo."""
    try:
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root, capture_output=True, text=True, timeout=1.5, check=True,
        ).stdout.strip()  # fmt: skip
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root, capture_output=True, text=True, timeout=1.5, check=True,
        ).stdout.strip()  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return ""
    return f"{branch}*" if dirty else branch


def display_path(root: Path) -> str:
    try:
        return f"~/{root.relative_to(Path.home())}"
    except ValueError:
        return str(root)


TITLE = "Architect CLI"
TAGLINE = ("OSGuild", "open-source coding assistant")
TIPS = ("/ commands", "@ attach a file", "esc cancel", "ctrl+c twice to quit")
GAP = "   "  # between the mark and the title beside it


def _pack(items: tuple[str, ...], width: int, separator: str) -> list[str]:
    """Join items into lines no wider than `width`, breaking only between items."""
    lines: list[str] = []
    line = ""
    for item in items:
        joined = f"{line}{separator}{item}" if line else item
        if line and len(joined) > width:
            lines.append(line)
            line = item
        else:
            line = joined
    if line:
        lines.append(line)
    return lines


def _dim(text: str) -> Content:
    return Content.from_markup("[dim]$t[/dim]", t=text)


def banner(root: Path, branch: str, width: int = 80) -> Content:
    """The start screen. Narrow panes get the title under the mark, not beside it."""
    mark = [Content.from_markup(line) for line in LOGO]
    title = [Content.from_markup("[b]$t[/b]", t=TITLE), _dim(f"v{__version__}")]
    mark_width = len(str(mark[0]))
    if width >= mark_width + len(GAP) + len(TITLE):
        first = (len(mark) - len(title)) // 2  # centre the title beside the mark
        beside = [Content("")] * len(mark)
        beside[first : first + len(title)] = title
        lines = [m + GAP + t for m, t in zip(mark, beside, strict=True)]
    else:
        lines = [*mark, Content(""), *title]
    where = (display_path(root), branch) if branch else (display_path(root),)
    lines += [
        Content(""),
        *(_dim(line) for line in _pack(TAGLINE, width, " · ")),
        *(_dim(line) for line in _pack(where, width, "  ")),
        Content(""),
        *(_dim(line) for line in _pack(TIPS, width, GAP)),
    ]
    return Content("\n").join(lines)


class Banner(Static):
    """Lays the start screen out for its own width, again whenever that changes."""

    def __init__(self, root: Path, branch: str, *, classes: str | None = None) -> None:
        super().__init__(banner(root, branch), classes=classes)
        self.root = root
        self.branch = branch

    def on_resize(self, event: events.Resize) -> None:
        self.update(banner(self.root, self.branch, event.size.width))
