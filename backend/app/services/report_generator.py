import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from ..config import settings

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="H1", fontSize=16, spaceAfter=12, textColor=colors.HexColor("#1a2b4c")))
styles.add(ParagraphStyle(name="H2", fontSize=12, spaceAfter=8, textColor=colors.HexColor("#1a2b4c")))
styles.add(ParagraphStyle(name="Small", fontSize=9, textColor=colors.grey))


def generate_report(case, run, candidates: list[dict], evidence: list[dict],
                     risk: dict, typologies: list[dict]) -> str:
    os.makedirs(settings.report_storage_path, exist_ok=True)
    path = os.path.join(settings.report_storage_path, f"report_{run.id}.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm)
    story = []

    story.append(Paragraph("Investigation Report — Crypto Fraud Attribution", styles["H1"]))
    story.append(Paragraph(
        f"Case: {case.case_number} — {case.title}<br/>"
        f"Analysis Run: {run.id}<br/>"
        f"Root wallet: {run.root_wallet}<br/>"
        f"Generated: {datetime.utcnow().isoformat()}Z<br/>"
        f"Algorithm version: {run.algorithm_version} · Data version: {run.data_version}",
        styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph(
        "This report is decision-support output, not a legal or financial determination. "
        "All attributions are analytical confidence estimates linked to on-chain evidence.",
        styles["Small"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Attribution Candidates", styles["H2"]))
    if candidates:
        data = [["Rank", "Entity", "Type", "Confidence", "Band", "Direct Deposit"]]
        for c in candidates:
            data.append([c["rank"], c["entity_name"], c["entity_type"],
                         f"{c['confidence']:.2f}", c["confidence_band"],
                         "Yes" if c["direct_deposit_flag"] else "No"])
        t = Table(data, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a2b4c")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(t)
        story.append(Spacer(1, 8))
        top = candidates[0]
        story.append(Paragraph(
            f"<b>{top['entity_name']}</b> is the highest-ranked attribution candidate with "
            f"{top['confidence_band']} analytical confidence based on on-chain path evidence and "
            f"label-registry matching. Beneficial ownership is not established.",
            styles["Normal"]))
    else:
        story.append(Paragraph("No labeled exchange/VASP candidates were reached within the trace depth. "
                                "Attribution remains UNKNOWN.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Risk Assessment", styles["H2"]))
    story.append(Paragraph(f"Score: {risk['score']}/100 — Severity: {risk['severity']}", styles["Normal"]))
    rdata = [["Factor", "Contribution"]] + [[k.replace("_", " ").title(), v] for k, v in risk["factors"].items() if v > 0]
    if len(rdata) > 1:
        rt = Table(rdata, hAlign="LEFT")
        rt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4c1a1a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(Spacer(1, 6))
        story.append(rt)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Detected Typologies", styles["H2"]))
    if typologies:
        for t in typologies:
            story.append(Paragraph(f"<b>{t['pattern_name']}</b> ({t['rule_id']}, confidence {t['confidence']:.2f})", styles["Normal"]))
            story.append(Paragraph(t["explanation"], styles["Small"]))
            story.append(Spacer(1, 6))
    else:
        story.append(Paragraph("No laundering typologies detected.", styles["Normal"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Evidence Log", styles["H2"]))
    if evidence:
        edata = [["Type", "Source", "Description", "Confidence"]]
        for e in evidence[:30]:
            edata.append([e["evidence_type"], e["source_type"], e["description"][:70], f"{e['confidence']:.2f}"])
        et = Table(edata, hAlign="LEFT", colWidths=[3*cm, 2.5*cm, 8*cm, 2*cm])
        et.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a2b4c")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(et)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Limitations & Methodology", styles["H2"]))
    story.append(Paragraph(
        "Attribution is derived from observed on-chain transaction paths combined with a curated "
        "label registry and deterministic scoring. This does not identify a real-world beneficial "
        "owner, does not constitute legal guilt, and does not guarantee correctness where evidence "
        "is limited. Confidence bands reflect analytical certainty, not legal certainty.",
        styles["Normal"]))

    doc.build(story)
    return path
