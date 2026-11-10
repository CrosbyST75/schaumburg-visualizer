from pathlib import Path
from typing import Any, Protocol, Sequence, runtime_checkable

from matplotlib.figure import Figure


class ReportBuilder(Protocol):
    def heading(self, text: str, level: int = 1) -> None: ...
    def paragraph(self, text: str, markdown: bool = False) -> None: ...
    def figure(self, fig: Figure, caption: str = "") -> None: ...
    def table(
        self,
        rows: Sequence[Sequence[Any]],
        header: Sequence[str] | None = None,
        caption: str = "",
        col_widths: Sequence[float] | None = None,
    ) -> None: ...

    def page_break(self) -> None: ...
    def save(self, filepath: Path) -> None: ...


@runtime_checkable
class Report(Protocol):
    # This protocol dictates that a report node must be able to write to a file.
    # filepath (Path) : name of the file that will be written to.
    def render_section(self, doc: ReportBuilder): ...
