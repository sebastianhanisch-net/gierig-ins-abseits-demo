"""PDF-Zusammenfassung des aktuellen Stands (fpdf2, nur Kernschriften, darum Zeichen außerhalb von Latin-1 umschreiben)."""

from fpdf import FPDF

ERSATZ = {
    "−": "-", "–": "-", "→": "->", "←": "<-", "ρ": "rho", "ε": "eps", "V̂": "V^", "≤": "<=", "≥": ">=", "„": '"', "“": '"', "’": "'",
    "\u202f": " ", "…": "...", "×": "x",
}


def latin1(text: str) -> str:
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def bericht(titel: str, abschnitte: list) -> bytes:
    """abschnitte: Liste aus (Überschrift, [Zeilen])."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 9, latin1(titel), new_x="LMARGIN", new_y="NEXT")
    for ueberschrift, zeilen in abschnitte:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 7, latin1(ueberschrift), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for zeile in zeilen:
            pdf.multi_cell(0, 5.5, latin1(zeile), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
