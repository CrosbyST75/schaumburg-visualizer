from pathlib import Path

from src.schaumburg_visualizer.utils.fpdf_wrapper import FpdfBuilder

pdf = FpdfBuilder("Test Title")
pdf.heading("Humanoid Validation Report")
pdf.paragraph("Example text here doing example things")
example = [("Test", "egg"), (1, "Wowza")]
pdf.table(rows=example)
pdf.save(Path("test.pdf"))
