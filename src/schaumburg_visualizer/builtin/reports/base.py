from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class Report(Protocol):
    # This protocol dictates that a report node must be able to write to a file.
    # filepath (Path) : name of the file that will be written to.
    def render_report(self, filepath: Path): ...
