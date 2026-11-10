from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Protocol, Sequence

import matplotlib.pyplot as plt
from fpdf import FPDF
from fpdf.fonts import FontFace
from matplotlib.figure import Figure


class _PDF(FPDF):
    """FPDF subclass with a running header on every page and a numbered footer."""

    def __init__(
        self, report_title: str, header_right: str, family: str, **kwargs: Any
    ):
        super().__init__(**kwargs)
        self.report_title = report_title
        self.header_right = header_right
        self.family = family

    def header(self) -> None:
        # Title on the left, subtitle/date on the right, rule underneath.
        self.set_font(self.family, "B", 10)
        self.cell(self.epw / 2, 6, self.report_title)
        self.set_font(self.family, "", 9)
        self.set_text_color(100)
        self.cell(
            self.epw / 2, 6, self.header_right, align="R", new_x="LMARGIN", new_y="NEXT"
        )
        y = self.get_y() + 1
        self.set_draw_color(180)
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.set_draw_color(0)
        self.set_text_color(0)
        self.ln(6)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font(self.family, "I", 8)
        self.set_text_color(128)
        # {nb} is replaced by the total page count when the PDF is written.
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")
        self.set_text_color(0)


class FpdfBuilder:
    # Font sizes (pt) and space above (mm) for heading levels 1-3.
    HEADING_SIZES = {1: 16, 2: 13, 3: 11}
    HEADING_SPACE = {1: 6, 2: 4, 3: 3}
    BODY_SIZE = 10
    LINE_HEIGHT = 5  # mm

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        page_format: str = "A4",
        toc: bool = False,
        float_fmt: str = "{:.4g}",
        figure_width: float = 0.85,
        fonts: dict[str, str] | None = None,
    ):
        """
        title, subtitle : shown in the header at the top of every page.
        toc             : put a clickable table of contents on page 1 (content
                          then starts on page 2).
        float_fmt       : format applied to floats in tables.
        figure_width    : default figure width as a fraction of the text width.
        fonts           : optional TTF paths keyed by style ("", "B", "I") for
                          full Unicode (e.g. Greek letters). Without this, the
                          built-in Helvetica only supports Latin-1 characters.
        """
        family = "Helvetica"
        if fonts:
            family = "ReportFont"
        stamp = f"{datetime.now():%Y-%m-%d %H:%M}"
        header_right = f"{subtitle} | {stamp}" if subtitle else stamp
        self.pdf = _PDF(title, header_right, family, format=page_format)
        if fonts:
            for style, path in fonts.items():
                self.pdf.add_font(family, style, path)

        self.family = family
        self.float_fmt = float_fmt
        self.figure_width = figure_width
        self._fig_count = 0
        self._table_count = 0

        self.pdf.set_auto_page_break(auto=True, margin=20)
        self.pdf.set_title(title)
        self.pdf.add_page()  # header() draws automatically on every new page
        if toc:
            # Reserves page 1; _render_toc runs when the PDF is written, once
            # every section's page number is known. Triggers a page break.
            self.pdf.insert_toc_placeholder(self._render_toc)

    # -- document structure ------------------------------------------------

    def _render_toc(self, pdf: FPDF, outline: list) -> None:
        pdf.set_font(self.family, "B", 14)
        pdf.cell(0, 10, "Contents", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(self.family, "", self.BODY_SIZE)
        for section in outline:
            indent = 6 * section.level
            link = pdf.add_link(page=section.page_number)
            pdf.set_x(pdf.l_margin + indent)
            pdf.cell(pdf.epw - indent - 15, 6, section.name, link=link)
            pdf.cell(
                15,
                6,
                str(section.page_number),
                align="R",
                link=link,
                new_x="LMARGIN",
                new_y="NEXT",
            )

    # -- ReportBuilder methods ----------------------------------------------

    def heading(self, text: str, level: int = 1) -> None:
        pdf = self.pdf
        level = min(max(level, 1), 3)
        # Keep headings with the content that follows: if there isn't room
        # for a few lines below the heading, start a new page instead.
        if pdf.will_page_break(self.HEADING_SPACE[level] + 30):
            pdf.add_page()
        else:
            pdf.ln(self.HEADING_SPACE[level])
        pdf.start_section(text, level=level - 1, strict=False)  # TOC/outline entry
        pdf.set_font(self.family, "B", self.HEADING_SIZES[level])
        pdf.multi_cell(
            0, self.HEADING_SIZES[level] * 0.5, text, new_x="LMARGIN", new_y="NEXT"
        )
        pdf.ln(2)

    def paragraph(self, text: str, markdown: bool = False) -> None:
        """markdown=True enables **bold** and __italic__ inline markup."""
        pdf = self.pdf
        pdf.set_font(self.family, "", self.BODY_SIZE)
        pdf.multi_cell(
            0, self.LINE_HEIGHT, text, markdown=markdown, new_x="LMARGIN", new_y="NEXT"
        )
        pdf.ln(2)

    def figure(
        self,
        fig: Figure,
        caption: str = "",
        width: float | None = None,
        dpi: int = 150,
        close: bool = True,
    ) -> None:
        pdf = self.pdf
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
        fig_w, fig_h = fig.get_size_inches()
        if close:
            plt.close(fig)
        buf.seek(0)

        w = pdf.epw * (width or self.figure_width)
        h = w * fig_h / fig_w  # approximate; bbox_inches may trim slightly
        caption_h = 8 if caption else 0
        if pdf.will_page_break(h + caption_h):
            pdf.add_page()

        pdf.image(buf, x=pdf.l_margin + (pdf.epw - w) / 2, w=w)
        if caption:
            self._fig_count += 1
            pdf.set_font(self.family, "I", 9)
            pdf.multi_cell(
                0,
                5,
                f"Figure {self._fig_count}: {caption}",
                align="C",
                new_x="LMARGIN",
                new_y="NEXT",
            )
        pdf.ln(3)

    def table(
        self,
        rows: Sequence[Sequence[Any]],
        header: Sequence[str] | None = None,
        caption: str = "",
        col_widths: Sequence[float] | None = None,
    ) -> None:
        """
        rows       : data rows; floats are formatted with float_fmt.
        header     : optional column names (bold, shaded, repeated on page breaks).
        col_widths : optional relative widths, e.g. (2, 1, 1).
        """
        pdf = self.pdf
        if caption:
            self._table_count += 1
            if pdf.will_page_break(20):
                pdf.add_page()
            pdf.set_font(self.family, "I", 9)
            pdf.multi_cell(
                0,
                5,
                f"Table {self._table_count}: {caption}",
                new_x="LMARGIN",
                new_y="NEXT",
            )

        all_rows = ([list(header)] if header else []) + [list(r) for r in rows]
        pdf.set_font(self.family, "", 9)
        with pdf.table(
            first_row_as_headings=bool(header),
            headings_style=FontFace(emphasis="BOLD", fill_color=(225, 225, 225)),
            col_widths=tuple(col_widths) if col_widths else None,
            text_align="LEFT",
            line_height=self.LINE_HEIGHT + 1,
        ) as tbl:
            for row in all_rows:
                r = tbl.row()
                for value in row:
                    r.cell(self._fmt(value))
        pdf.ln(4)

    def page_break(self) -> None:
        self.pdf.add_page()

    def save(self, filepath: Path) -> None:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        self.pdf.output(str(filepath))

    # -- helpers ------------------------------------------------------------

    def _fmt(self, value: Any) -> str:
        if isinstance(value, float):
            return self.float_fmt.format(value)
        return str(value)
