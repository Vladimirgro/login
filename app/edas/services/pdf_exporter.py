from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import Image as RLImage
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.edas.services.endemic_channel import EndemicChannelData, render_endemic_channel_png
from app.edas.services.olap_catalog import format_institucion_display, format_jurisdiccion_display

_FONTS_DIR = Path(__file__).resolve().parent.parent / "static" / "fonts"
_PDF_FONTS_CACHE: dict[str, str] | None = None


def _get_pdf_fonts() -> dict[str, str]:
    """Registra la familia Montserrat TrueType (.ttf) en ReportLab con respaldo a Helvetica."""
    global _PDF_FONTS_CACHE
    if _PDF_FONTS_CACHE is not None:
        return _PDF_FONTS_CACHE

    ttf_map = {
        "Montserrat": _FONTS_DIR / "Montserrat-Regular.ttf",
        "Montserrat-Bold": _FONTS_DIR / "Montserrat-Bold.ttf",
        "Montserrat-Italic": _FONTS_DIR / "Montserrat-Italic.ttf",
        "Montserrat-BoldItalic": _FONTS_DIR / "Montserrat-BoldItalic.ttf",
    }

    if all(p.is_file() for p in ttf_map.values()):
        try:
            registered = set(pdfmetrics.getRegisteredFontNames())
            for font_name, font_path in ttf_map.items():
                if font_name not in registered:
                    pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
            pdfmetrics.registerFontFamily(
                "Montserrat",
                normal="Montserrat",
                bold="Montserrat-Bold",
                italic="Montserrat-Italic",
                boldItalic="Montserrat-BoldItalic",
            )
            _PDF_FONTS_CACHE = {
                "regular": "Montserrat",
                "bold": "Montserrat-Bold",
                "italic": "Montserrat-Italic",
                "bold_italic": "Montserrat-BoldItalic",
            }
            return _PDF_FONTS_CACHE
        except Exception:
            pass

    _PDF_FONTS_CACHE = {
        "regular": "Helvetica",
        "bold": "Helvetica-Bold",
        "italic": "Helvetica-Oblique",
        "bold_italic": "Helvetica-BoldOblique",
    }
    return _PDF_FONTS_CACHE


class _NumberedCanvas(pdf_canvas.Canvas):
    """Canvas con numeración de página ('Página X de Y') y pie institucional."""

    def __init__(self, *args, footer_left: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._footer_left = footer_left

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count: int):
        self.saveState()
        self.setStrokeColor(colors.HexColor("#D9C2C9"))
        self.setLineWidth(0.5)
        self.line(0.5 * inch, 0.48 * inch, letter[0] - 0.5 * inch, 0.48 * inch)
        self.setFont(_get_pdf_fonts()["regular"], 7.5)
        self.setFillColor(colors.HexColor("#64748B"))
        if self._footer_left:
            self.drawString(0.5 * inch, 0.32 * inch, self._footer_left)
        self.drawRightString(
            letter[0] - 0.5 * inch,
            0.32 * inch,
            f"Página {self._pageNumber} de {page_count}",
        )
        self.restoreState()


class PdfReportExporter:
    """Generador de reportes PDF institucionales (#691B31) con tablas por institución y subtotales por municipio."""

    PRIMARY = colors.HexColor("#691B31")
    PRIMARY_DARK = colors.HexColor("#4D1324")
    PRIMARY_SOFT = colors.HexColor("#F4E7EB")
    MUNI_SUBTOTAL = colors.HexColor("#F6ECEF")
    INST_SUBTOTAL = colors.HexColor("#EAD5DC")
    ZEBRA = colors.HexColor("#FAF5F7")
    BORDER = colors.HexColor("#D9C2C9")
    TEXT = colors.HexColor("#1E293B")
    MUTED = colors.HexColor("#475569")
    UP_BG = colors.HexColor("#FEE2E2")
    UP_FG = colors.HexColor("#991B1B")
    DOWN_BG = colors.HexColor("#DCFCE7")
    DOWN_FG = colors.HexColor("#166534")

    @staticmethod
    def _format_var(value: float | None) -> str:
        if value is None:
            return "—"
        return f"{value:+.2%}"

    @staticmethod
    def _build_logo(logo_path: Path | str | None, max_w: float = 1.45 * inch, max_h: float = 0.72 * inch):
        if not logo_path:
            return None
        path = Path(logo_path)
        if not path.is_file():
            return None
        try:
            with PILImage.open(path) as pil_img:
                orig_w, orig_h = pil_img.size
            if orig_w <= 0 or orig_h <= 0:
                return None
            scale = min(max_w / orig_w, max_h / orig_h)
            return RLImage(str(path), width=orig_w * scale, height=orig_h * scale)
        except Exception:
            return None

    def build_comparative_variation_pdf(
        self,
        institution_groups: list[dict],
        summary: dict[str, Any],
        filters: dict[str, Any],
        logo_path: Path | str | None = None,
        endemic_channels: list[EndemicChannelData] | None = None,
    ) -> BytesIO:
        """Genera un PDF en memoria con encabezado institucional, logo, tablas por institución y subtotales por municipio."""
        output = BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=letter,
            leftMargin=0.5 * inch,
            rightMargin=0.5 * inch,
            topMargin=0.45 * inch,
            bottomMargin=0.65 * inch,
            title="Enfermedades Diarreicas Agudas por institución",
            author="Subdirección de Epidemiología",
        )

        usable_width = letter[0] - 1.0 * inch
        styles = getSampleStyleSheet()
        fonts = _get_pdf_fonts()

        st_title = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName=fonts["bold"],
            fontSize=13,
            leading=16,
            alignment=TA_CENTER,
            textColor=self.PRIMARY,
        )
        st_subtitle = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName=fonts["bold"],
            fontSize=11,
            leading=14,
            alignment=TA_CENTER,
            textColor=self.TEXT,
        )
        st_meta = ParagraphStyle(
            "DocMeta",
            parent=styles["Normal"],
            fontName=fonts["bold"],
            fontSize=9.5,
            leading=12,
            alignment=TA_CENTER,
            textColor=self.MUTED,
        )
        st_section = ParagraphStyle(
            "SectionTitle",
            parent=styles["Normal"],
            fontName=fonts["bold"],
            fontSize=9.5,
            leading=12,
            alignment=TA_LEFT,
            textColor=self.PRIMARY,
        )
        st_th = ParagraphStyle(
            "TH",
            parent=styles["Normal"],
            fontName=fonts["bold"],
            fontSize=8.5,
            leading=10.5,
            alignment=TA_CENTER,
            textColor=colors.white,
        )
        st_cell = ParagraphStyle(
            "Cell",
            parent=styles["Normal"],
            fontName=fonts["regular"],
            fontSize=8,
            leading=10,
            alignment=TA_LEFT,
            textColor=self.TEXT,
        )
        st_num = ParagraphStyle(
            "Num",
            parent=st_cell,
            alignment=TA_RIGHT,
        )
        st_muni_sub = ParagraphStyle(
            "MuniSub",
            parent=st_cell,
            fontName=fonts["bold_italic"],
            textColor=self.PRIMARY_DARK,
        )
        st_muni_num = ParagraphStyle(
            "MuniSubNum",
            parent=st_muni_sub,
            alignment=TA_RIGHT,
        )
        st_inst_tot = ParagraphStyle(
            "InstTot",
            parent=st_cell,
            fontName=fonts["bold"],
            fontSize=8.5,
            textColor=self.PRIMARY_DARK,
        )
        st_inst_num = ParagraphStyle(
            "InstTotNum",
            parent=st_inst_tot,
            alignment=TA_RIGHT,
        )
        st_gt = ParagraphStyle(
            "GrandTot",
            parent=st_cell,
            fontName=fonts["bold"],
            fontSize=9,
            leading=11,
            textColor=colors.white,
        )
        st_gt_num = ParagraphStyle(
            "GrandTotNum",
            parent=st_gt,
            alignment=TA_RIGHT,
        )

        jur_display = format_jurisdiccion_display(filters.get("jurisdiccion", ""))
        anio_base = int(filters.get("anio_base", 2025))
        anio_comp = int(filters.get("anio_comparado", 2026))
        semana_fin = int(filters.get("semana_fin", 45))

        col_base = summary["col_base"]
        col_comp = summary["col_comp"]
        col_var = summary["col_var"]

        story = []

        header_paragraphs = [
            Paragraph("Subdirección de Epidemiología", st_title),
            Paragraph("Enfermedades Diarreicas Agudas por institución", st_subtitle),
            Paragraph(
                escape(f"Jurisdicción {jur_display}, {anio_base}-{anio_comp}, Hasta semana epidemiológica No. {semana_fin}"),
                st_meta,
            ),
        ]

        logo_flowable = self._build_logo(logo_path)
        if logo_flowable is not None:
            header_table = Table(
                [[logo_flowable, header_paragraphs, ""]],
                colWidths=[1.5 * inch, usable_width - 3.0 * inch, 1.5 * inch],
            )
            header_table.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (0, 0), (0, 0), "LEFT"),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LINEBELOW", (0, 0), (-1, 0), 1.5, self.PRIMARY),
                    ]
                )
            )
        else:
            header_table = Table([[header_paragraphs]], colWidths=[usable_width])
            header_table.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LINEBELOW", (0, 0), (-1, 0), 1.5, self.PRIMARY),
                    ]
                )
            )
        story.append(header_table)
        story.append(Spacer(1, 10))

        col_widths = [
            1.65 * inch,
            3.35 * inch,
            0.78 * inch,
            0.78 * inch,
            0.94 * inch,
        ]

        if not institution_groups:
            story.append(Paragraph("Sin resultados para los filtros seleccionados.", st_cell))
        else:
            for group in institution_groups:
                inst_display = group.get("display_name") or format_institucion_display(group["name"])
                sec_table = Table(
                    [[Paragraph(escape(f"Institución: {inst_display} ({group['row_count']} unidades)"), st_section)]],
                    colWidths=[usable_width],
                )
                sec_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, -1), self.PRIMARY_SOFT),
                            ("LINEBEFORE", (0, 0), (0, -1), 3, self.PRIMARY),
                            ("BOX", (0, 0), (-1, -1), 0.4, self.BORDER),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(sec_table)

                table_rows = [
                    [
                        Paragraph("Municipio", st_th),
                        Paragraph("Unidad médica", st_th),
                        Paragraph(escape(col_base), st_th),
                        Paragraph(escape(col_comp), st_th),
                        Paragraph("Variación %", st_th),
                    ]
                ]
                table_style_cmds = [
                    ("BACKGROUND", (0, 0), (-1, 0), self.PRIMARY),
                    ("GRID", (0, 0), (-1, -1), 0.35, self.BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]

                row_idx = 1
                for muni in group["municipalities"]:
                    for unit_offset, rec in enumerate(muni["rows"]):
                        var_val = rec.get(col_var)
                        var_style = st_num
                        if var_val is not None and var_val > 0:
                            var_style = ParagraphStyle("VarUp", parent=st_num, fontName=fonts["bold"], textColor=self.UP_FG)
                            table_style_cmds.append(("BACKGROUND", (4, row_idx), (4, row_idx), self.UP_BG))
                        elif var_val is not None and var_val < 0:
                            var_style = ParagraphStyle("VarDown", parent=st_num, fontName=fonts["bold"], textColor=self.DOWN_FG)
                            table_style_cmds.append(("BACKGROUND", (4, row_idx), (4, row_idx), self.DOWN_BG))

                        if unit_offset % 2 == 1:
                            table_style_cmds.append(("BACKGROUND", (0, row_idx), (3, row_idx), self.ZEBRA))
                            if var_val is None or var_val == 0:
                                table_style_cmds.append(("BACKGROUND", (4, row_idx), (4, row_idx), self.ZEBRA))

                        table_rows.append(
                            [
                                Paragraph(escape(str(rec.get("Municipio", ""))), st_cell),
                                Paragraph(escape(str(rec.get("Unidad médica", ""))), st_cell),
                                Paragraph(f"{int(rec.get(col_base, 0)):,}", st_num),
                                Paragraph(f"{int(rec.get(col_comp, 0)):,}", st_num),
                                Paragraph(self._format_var(var_val), var_style),
                            ]
                        )
                        row_idx += 1

                    table_rows.append(
                        [
                            Paragraph(escape(f"Subtotal {muni['name']}"), st_muni_sub),
                            "",
                            Paragraph(f"{muni['total_base']:,}", st_muni_num),
                            Paragraph(f"{muni['total_comp']:,}", st_muni_num),
                            Paragraph(self._format_var(muni["total_var"]), st_muni_num),
                        ]
                    )
                    table_style_cmds.extend(
                        [
                            ("SPAN", (0, row_idx), (1, row_idx)),
                            ("BACKGROUND", (0, row_idx), (-1, row_idx), self.MUNI_SUBTOTAL),
                            ("LINEABOVE", (0, row_idx), (-1, row_idx), 0.6, self.PRIMARY),
                            ("LINEBELOW", (0, row_idx), (-1, row_idx), 0.6, self.PRIMARY),
                            ("LEFTPADDING", (0, row_idx), (0, row_idx), 10),
                        ]
                    )
                    row_idx += 1

                table_rows.append(
                    [
                        Paragraph(escape(f"Total {inst_display}"), st_inst_tot),
                        "",
                        Paragraph(f"{group['total_base']:,}", st_inst_num),
                        Paragraph(f"{group['total_comp']:,}", st_inst_num),
                        Paragraph(self._format_var(group["total_var"]), st_inst_num),
                    ]
                )
                table_style_cmds.extend(
                    [
                        ("SPAN", (0, row_idx), (1, row_idx)),
                        ("BACKGROUND", (0, row_idx), (-1, row_idx), self.INST_SUBTOTAL),
                        ("LINEABOVE", (0, row_idx), (-1, row_idx), 0.8, self.PRIMARY),
                        ("LINEBELOW", (0, row_idx), (-1, row_idx), 1.4, self.PRIMARY),
                        ("TOPPADDING", (0, row_idx), (-1, row_idx), 4),
                        ("BOTTOMPADDING", (0, row_idx), (-1, row_idx), 4),
                    ]
                )

                inst_table = Table(table_rows, colWidths=col_widths, repeatRows=1)
                inst_table.setStyle(TableStyle(table_style_cmds))
                story.append(inst_table)
                story.append(Spacer(1, 10))

            gt_table = Table(
                [
                    [
                        Paragraph(
                            escape(f"TOTAL GENERAL (Jurisdicción {jur_display} · Semanas 01-{semana_fin:02d})"),
                            st_gt,
                        ),
                        "",
                        Paragraph(f"{summary['total_base']:,}", st_gt_num),
                        Paragraph(f"{summary['total_comp']:,}", st_gt_num),
                        Paragraph(self._format_var(summary["total_var"]), st_gt_num),
                    ]
                ],
                colWidths=col_widths,
            )
            gt_table.setStyle(
                TableStyle(
                    [
                        ("SPAN", (0, 0), (1, 0)),
                        ("BACKGROUND", (0, 0), (-1, -1), self.PRIMARY),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(gt_table)

        chart_buffers: list[BytesIO] = []
        if endemic_channels:
            story.append(PageBreak())
            first_ch = endemic_channels[0]
            ch_header = Table(
                [
                    [
                        [
                            Paragraph("Canales Endémicos · Enfermedades Diarreicas Agudas", st_title),
                            Paragraph(
                                escape(
                                    f"Jurisdicción {jur_display} · {first_ch.anio_objetivo}"
                                    f" (Hasta semana epidemiológica No. {first_ch.semana_corte})"
                                ),
                                st_meta,
                            ),
                        ]
                    ]
                ],
                colWidths=[usable_width],
            )
            ch_header.setStyle(
                TableStyle(
                    [
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LINEBELOW", (0, 0), (-1, 0), 1.5, self.PRIMARY),
                    ]
                )
            )
            story.append(ch_header)
            story.append(Spacer(1, 8))

            zone_colors = {
                "exito": (colors.HexColor("#DCFCE7"), colors.HexColor("#166534")),
                "seguridad": (colors.HexColor("#FEF9C3"), colors.HexColor("#854D0E")),
                "alarma": (colors.HexColor("#FEE2E2"), colors.HexColor("#991B1B")),
                "epidemia": (colors.HexColor("#691B31"), colors.white),
            }

            for ch in endemic_channels:
                z_bg, z_fg = zone_colors.get(ch.current_week_zone_key, (self.PRIMARY_SOFT, self.PRIMARY))
                st_zone = ParagraphStyle(
                    f"Zone_{ch.key}",
                    parent=styles["Normal"],
                    fontName=fonts["bold"],
                    fontSize=8,
                    leading=10,
                    alignment=TA_RIGHT,
                    textColor=z_fg,
                )
                stats = ch.current_week_stats
                status_text = f"Sem. {stats['week']} | {ch.current_week_zone} "

                ch_bar = Table(
                    [
                        [
                            Paragraph(escape(ch.title), st_section),
                            Paragraph(escape(status_text), st_zone),
                        ]
                    ],
                    colWidths=[usable_width * 0.48, usable_width * 0.52],
                )
                ch_bar.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, 0), self.PRIMARY_SOFT),
                            ("BACKGROUND", (1, 0), (1, 0), z_bg),
                            ("LINEBEFORE", (0, 0), (0, 0), 3, self.PRIMARY),
                            ("BOX", (0, 0), (-1, -1), 0.4, self.BORDER),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )

                buf = render_endemic_channel_png(ch, width_in=8.4, height_in=3.25, dpi=180)
                chart_buffers.append(buf)
                img = RLImage(buf, width=usable_width, height=2.9 * inch)

                story.append(KeepTogether([ch_bar, Spacer(1, 3), img, Spacer(1, 10)]))

        footer_left = f"Fuente: SINAVE | Entidad: {filters.get('entidad', '13 Hidalgo')}"

        doc.build(
            story,
            canvasmaker=lambda *args, **kwargs: _NumberedCanvas(*args, footer_left=footer_left, **kwargs),
        )
        output.seek(0)
        return output
