from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.app.core.config import BASE_DIR, get_settings

settings = get_settings()


class PDFReportService:
    """Generates professional ReportLab PDFs for individual reports and citywide analytics."""

    def __init__(self) -> None:
        self.output_dir = settings.reports_path
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            "SarthiTitle",
            parent=self.styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=6,
        )
        self.subtitle_style = ParagraphStyle(
            "SarthiSubtitle",
            parent=self.styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#475569"),
            spaceAfter=14,
        )
        self.section_style = ParagraphStyle(
            "SarthiSection",
            parent=self.styles["Heading2"],
            fontSize=13,
            textColor=colors.HexColor("#0F766E"),
            spaceBefore=10,
            spaceAfter=6,
        )

    def generate_report_pdf(self, report_data: Dict[str, Any]) -> Path:
        filename = f"SARTHI_Report_{report_data['report_code']}_{uuid.uuid4().hex[:6]}.pdf"
        out_path = self.output_dir / filename

        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )
        story: List[Any] = []

        story.append(Paragraph("SARTHI AI: Road Damage Intelligence & Community Reporting Platform", self.title_style))
        story.append(
            Paragraph(
                f"Official Road Damage Inspection Dossier | Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
                self.subtitle_style,
            )
        )

        # Summary metadata table
        conf_str = (
            f"{report_data['ai_confidence'] * 100:.1f}%"
            if report_data.get("ai_confidence") is not None
            else "N/A (Manual / No Detection)"
        )
        meta_rows = [
            ["Report ID", str(report_data.get("report_code", report_data.get("id")))],
            ["Title", str(report_data.get("title", ""))],
            ["Damage Category", str(report_data.get("damage_category", ""))],
            ["Severity", str(report_data.get("severity", ""))],
            ["Current Status", str(report_data.get("status", ""))],
            ["Location / Address", str(report_data.get("address") or "Not specified")],
            ["Ward", str(report_data.get("ward") or "Not specified")],
            ["Coordinates (Lat, Lng)", f"{report_data.get('latitude')}, {report_data.get('longitude')}"],
            ["Reported Date", str(report_data.get("created_at", ""))],
            ["AI Model Used", str(report_data.get("ai_model_used") or "None")],
            ["AI Confidence Score", conf_str],
        ]
        table = Table(meta_rows, colWidths=[2.1 * inch, 4.6 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0F172A")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

        story.append(Paragraph("Citizen Description", self.section_style))
        story.append(Paragraph(str(report_data.get("description", "")), self.styles["Normal"]))

        # AI Detection details from MongoDB if present
        ai_meta = report_data.get("ai_metadata") or {}
        detections = ai_meta.get("detections") or []
        if detections:
            story.append(Paragraph("AI Detection Breakdown", self.section_style))
            det_rows = [["#", "Label", "Code", "Confidence", "Bounding Box (x1, y1, x2, y2)"]]
            for i, d in enumerate(detections, start=1):
                det_rows.append(
                    [
                        str(i),
                        str(d.get("label", "")),
                        str(d.get("damage_code", "")),
                        f"{float(d.get('confidence', 0)) * 100:.1f}%",
                        ", ".join(str(v) for v in d.get("bbox_xyxy", [])),
                    ]
                )
            det_table = Table(det_rows, colWidths=[0.4 * inch, 2.0 * inch, 0.8 * inch, 1.0 * inch, 2.5 * inch])
            det_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(det_table)

        # Uploaded & Annotated Images
        images = report_data.get("images") or []
        img_cells: List[Any] = []
        img_captions: List[str] = []
        for img_rec in images:
            rel = img_rec.get("file_path", "")
            candidate = Path(rel) if Path(rel).is_absolute() else BASE_DIR / rel
            if candidate.exists() and candidate.is_file():
                try:
                    rl_img = Image(str(candidate), width=3.1 * inch, height=2.2 * inch, kind="proportional")
                    img_cells.append(rl_img)
                    img_captions.append(f"{img_rec.get('image_type', 'image').title()} Image")
                except Exception:
                    pass

        if img_cells:
            story.append(Paragraph("Photographic Evidence & AI Annotation", self.section_style))
            # Pair up to 2 images side by side
            paired = [img_cells[:2], img_captions[:2]]
            img_tbl = Table(paired, colWidths=[3.3 * inch] * len(img_cells[:2]))
            img_tbl.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTSIZE", (0, 1), (-1, 1), 9),
                        ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#475569")),
                    ]
                )
            )
            story.append(img_tbl)

        # Municipal Review Notes
        notes = report_data.get("municipal_notes") or []
        story.append(Paragraph("Municipal Review Notes", self.section_style))
        if notes:
            for n in notes:
                author = n.get("author_name") or f"Officer #{n.get('author_id')}"
                story.append(
                    Paragraph(
                        f"<b>{author}</b> ({n.get('created_at', '')}): {n.get('note', '')}",
                        self.styles["Normal"],
                    )
                )
                story.append(Spacer(1, 4))
        else:
            story.append(Paragraph("No municipal review notes recorded yet.", self.styles["Normal"]))

        # Status History
        history = report_data.get("status_history") or []
        if history:
            story.append(Paragraph("Status Audit Timeline", self.section_style))
            hist_rows = [["Timestamp", "From", "To", "Comment"]]
            for h in history:
                hist_rows.append(
                    [
                        str(h.get("changed_at", ""))[:19],
                        str(h.get("old_status") or "Initial"),
                        str(h.get("new_status", "")),
                        str(h.get("comment") or ""),
                    ]
                )
            hist_table = Table(hist_rows, colWidths=[1.5 * inch, 1.1 * inch, 1.1 * inch, 3.0 * inch])
            hist_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(hist_table)

        doc.build(story)
        return out_path

    def generate_analytics_pdf(self, analytics_data: Dict[str, Any]) -> Path:
        filename = f"SARTHI_Analytics_Summary_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"
        out_path = self.output_dir / filename

        doc = SimpleDocTemplate(str(out_path), pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        story: List[Any] = []

        story.append(Paragraph("SARTHI AI: Municipal Road Damage Analytics Summary", self.title_style))
        story.append(
            Paragraph(
                f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Total Reports: {analytics_data.get('total_reports', 0)}",
                self.subtitle_style,
            )
        )

        def add_breakdown_table(heading: str, items: List[Dict[str, Any]], key_label: str) -> None:
            story.append(Paragraph(heading, self.section_style))
            rows = [[key_label, "Count"]]
            for item in items:
                rows.append([str(item.get("name", "")), str(item.get("count", 0))])
            if len(rows) == 1:
                rows.append(["No records", "0"])
            tbl = Table(rows, colWidths=[4.2 * inch, 2.3 * inch])
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(tbl)

        add_breakdown_table("Damage Category Distribution", analytics_data.get("by_category", []), "Category")
        add_breakdown_table("Severity Distribution", analytics_data.get("by_severity", []), "Severity")
        add_breakdown_table("Report Status Distribution", analytics_data.get("by_status", []), "Status")
        add_breakdown_table("Top Affected Locations / Wards", analytics_data.get("by_location", []), "Ward / Location")

        doc.build(story)
        return out_path


pdf_service = PDFReportService()

