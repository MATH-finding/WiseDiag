from __future__ import annotations

import io
from datetime import datetime, timezone

from app.modules.consultations.models import ConsultationModel
from app.modules.patients.models import PatientModel


class ConsultationPdfExportUnavailableError(RuntimeError):
    pass



def generate_consultation_pdf(consultation: ConsultationModel, patient: PatientModel | None) -> bytes:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise ConsultationPdfExportUnavailableError(
            "PDF 导出依赖未安装，请先安装 reportlab。"
        ) from exc

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    font_name = "STSong-Light"

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=18,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=20,
        alignment=1,
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=12,
        textColor=colors.HexColor("#16213e"),
        spaceAfter=10,
        spaceBefore=15,
    )
    normal_style = ParagraphStyle(
        "CustomNormal",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        leading=14,
    )
    disclaimer_style = ParagraphStyle(
        "DisclaimerStyle",
        parent=normal_style,
        textColor=colors.grey,
        fontSize=9,
        alignment=1,
    )
    safety_style = ParagraphStyle(
        "SafetyStyle",
        parent=normal_style,
        textColor=colors.HexColor("#856404"),
        backColor=colors.HexColor("#fff3cd"),
        borderPadding=10,
    )

    story: list[object] = []

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    visit_date = consultation.visit_date or (
        consultation.created_at.strftime("%Y-%m-%d") if consultation.created_at else "-"
    )
    created_at = consultation.created_at.strftime("%Y-%m-%d %H:%M") if consultation.created_at else "-"
    reviewed_at = consultation.reviewed_at.strftime("%Y-%m-%d %H:%M") if consultation.reviewed_at else "-"
    review_status_label = {
        "pending": "待复核",
        "reviewed": "已复核",
        "needs_followup": "需补充随访",
    }.get(consultation.review_status, consultation.review_status or "待复核")
    review_disposition_label = {
        "accept": "采纳当前结论",
        "accept_with_edits": "采纳并补充",
        "needs_followup": "需补充随访",
    }.get(consultation.review_disposition, consultation.review_disposition or "待复核")

    story.append(Paragraph("慧诊AI 问诊报告", title_style))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(f"<b>报告生成时间：</b>{generated_at}", normal_style))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("患者信息", heading_style))
    patient_table = Table(
        [
            ["患者姓名", patient.patient_name if patient else "未知", "年龄", patient.age if patient else consultation.age_snapshot or "-"],
            ["性别", patient.gender if patient else consultation.gender_snapshot or "-", "特殊人群", patient.special_population if patient else consultation.special_population or "无"],
        ],
        colWidths=[3 * cm, 4 * cm, 3 * cm, 5 * cm],
    )
    _style_key_value_table(patient_table, TableStyle, colors, font_name)
    story.append(patient_table)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("问诊信息", heading_style))
    consultation_table = Table(
        [
            ["就诊日期", visit_date, "记录时间", created_at],
            ["患者快照", f"{consultation.gender_snapshot or '-'} / {consultation.age_snapshot or '-'} 岁", "风险等级", consultation.risk_level or "待评估"],
        ],
        colWidths=[3 * cm, 4 * cm, 3 * cm, 5 * cm],
    )
    _style_key_value_table(consultation_table, TableStyle, colors, font_name)
    story.append(consultation_table)
    story.append(Spacer(1, 0.3 * cm))

    _append_section(story, Paragraph, "主诉", consultation.chief_complaint or "待补充", heading_style, normal_style, Spacer, cm)
    _append_section(story, Paragraph, "现病史", consultation.present_illness or "待补充", heading_style, normal_style, Spacer, cm)
    _append_section(story, Paragraph, "既往史", consultation.past_history or "待补充", heading_style, normal_style, Spacer, cm)
    _append_section(story, Paragraph, "过敏史", consultation.allergy_history or "待补充", heading_style, normal_style, Spacer, cm)
    _append_section(story, Paragraph, "用药史", consultation.medication_history or "待补充", heading_style, normal_style, Spacer, cm)
    _append_section(story, Paragraph, "生命体征", consultation.vital_signs or "待补充", heading_style, normal_style, Spacer, cm)

    story.append(Paragraph("风险评估", heading_style))
    risk_table = Table(
        [
            ["风险等级", consultation.risk_level or "待评估"],
            ["命中风险标记", "、".join(consultation.detected_flags) if consultation.detected_flags else "暂未命中红牌症状"],
            ["转诊建议", consultation.referral_suggestion or "待补充"],
        ],
        colWidths=[3.2 * cm, 11.8 * cm],
    )
    risk_background = colors.HexColor("#fff3cd") if "高" in (consultation.risk_level or "") else colors.HexColor("#f0f0f0")
    _style_key_value_table(risk_table, TableStyle, colors, font_name, key_background=risk_background)
    story.append(risk_table)
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("医生复核", heading_style))
    if consultation.review_status == "pending":
        story.append(Paragraph("当前记录尚未完成医生复核。", normal_style))
    else:
        review_table = Table(
            [
                ["复核状态", review_status_label],
                ["复核结论", review_disposition_label],
                ["复核医生", consultation.reviewed_by_doctor_name or "-"],
                ["复核时间", reviewed_at],
            ],
            colWidths=[3.2 * cm, 11.8 * cm],
        )
        review_background = colors.HexColor("#d4edda") if consultation.review_status == "reviewed" else colors.HexColor("#fff3cd")
        _style_key_value_table(review_table, TableStyle, colors, font_name, key_background=review_background)
        story.append(review_table)
        if consultation.review_note:
            story.append(Spacer(1, 0.25 * cm))
            story.append(Paragraph(f"<b>复核备注：</b>{consultation.review_note}", normal_style))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("安全提示", heading_style))
    story.append(
        Paragraph(
            consultation.safety_note or "本报告仅供辅助参考，不替代医生诊断、正式诊断、处方与转诊决策。",
            safety_style,
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        Paragraph(
            consultation.disclaimer or "仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
            disclaimer_style,
        )
    )

    doc.build(story)
    pdf_content = buffer.getvalue()
    buffer.close()
    return pdf_content



def _style_key_value_table(table, TableStyle, colors, font_name: str, *, key_background=None) -> None:
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), key_background or colors.HexColor("#f0f0f0")),
                ("BACKGROUND", (2, 0), (2, -1), key_background or colors.HexColor("#f0f0f0")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )



def _append_section(story, Paragraph, title: str, body: str, heading_style, normal_style, Spacer, cm) -> None:
    story.append(Paragraph(title, heading_style))
    story.append(Paragraph(body, normal_style))
    story.append(Spacer(1, 0.25 * cm))
