import io
import os
import asyncio
import tempfile
import httpx
import base64
import json
import google.generativeai as genai
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, String, Rect, Circle, Line
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.core.config import settings

router = APIRouter()

from sqlalchemy.orm import Session
from sqlalchemy import func
from app import models
from app.api import deps
from fastapi import Depends

@router.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    contractType: str = Form("General Review"),
    urgency: str = Form("High"),
    stage: str = Form("Just Reviewing"),
    client_id: Optional[str] = Form(None),
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user)
):
    """
    Receives a PDF, sends it to Gemini for extraction, and persists the results to the database.
    """
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    try:
        content = await file.read()
        pdf_bytes_b64 = base64.b64encode(content).decode('utf-8')
        
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-flash-latest")
        
        prompt = f"""You are a professional legal and risk analyst. 
        First, determine if the provided document is a legal contract or agreement.
        
        If it is NOT a legal contract, your JSON response must set "is_contract" to false and provide a friendly "rejection_reason" that politely explains what the file appears to be (e.g., "This appears to be a Resume/CV for...") and why it cannot be analyzed as a contract.
        If it IS a legal contract, set "is_contract" to true and perform the full analysis.

        Contract Type Hint: {contractType}
        Urgency: {urgency}
        Stage: {stage}
        
        Extract findings, metrics, and risks from this document as JSON. 
        Your response MUST be exclusively a valid JSON object matching the exact structure below:
        {{
            "is_contract": true,
            "rejection_reason": null,
            "confidence_score": 95.2,
            "risk_distribution": {{"low": 70, "medium": 20, "critical": 10}},
            "score_metrics": {{"Data": 90, "IP": 85, "Compliance": 75, "Liability": 60}},
            "executive_summary": "Extracted summary...",
            "critical_findings": [
                {{"issue": "Finding Title", "description": "Detailed description"}}
            ],
            "recommendations": [
                {{"section": "General", "issue": "Issue Name", "recommendation": "Suggested action"}}
            ]
        }}
        """
        
        response = model.generate_content([
            prompt,
            {"mime_type": "application/pdf", "data": pdf_bytes_b64}
        ])
        
        res_text = response.text.strip()
        # Clean up markdown formatting
        if res_text.startswith("```json"):
            res_text = res_text[7:]
        if res_text.endswith("```"):
            res_text = res_text[:-3]
        res_text = res_text.strip()
            
        data = json.loads(res_text)

        # --- VALIDATION INTERCEPTION ---
        if not data.get("is_contract", True):
            reason = data.get("rejection_reason", "The provided document does not appear to be a legal contract.")
            raise HTTPException(status_code=400, detail=reason)
        
        # --- PERSISTENCE LOGIC ---
        
        # 1. Determine overall risk level
        risk_dist = data.get("risk_distribution", {})
        critical_count = risk_dist.get("critical", 0)
        overall_risk = "Low"
        if critical_count > 15:
            overall_risk = "Critical"
        elif critical_count > 0 or risk_dist.get("medium", 0) > 30:
            overall_risk = "Medium"
            
        # 4. Save to Database
        db_doc = models.Document(
            user_id=current_user.id,
            client_id=client_id if client_id else None,
            name=file.filename,
            type="PDF",
            status="Analyzed",
            risk_level=overall_risk,
            nodes_count=len(data.get("criticalFindings", [])),
            analyzed_at=func.now()
        )
        db.add(db_doc)
        db.flush() # Get the ID
        
        # 3. Save Risk Scores
        score_metrics = data.get("score_metrics", {})
        for category, score in score_metrics.items():
            db.add(models.RiskScore(
                document_id=db_doc.id,
                category=category,
                score=int(score)
            ))
            
        # 4. Save Clauses (Critical Findings)
        findings = data.get("critical_findings", [])
        for f in findings:
            db.add(models.Clause(
                document_id=db_doc.id,
                clause_type=f.get("issue", "General"),
                count=1 # Individual finding
            ))
            
        db.commit()
        
        # Add metadata for the report generator
        data["overall_risk"] = overall_risk
        data["filename"] = file.filename
        
        return data
        
    except json.JSONDecodeError as decode_err:
        print(f"Failed to parse Gemini JSON output: {res_text}")
        raise HTTPException(status_code=500, detail="AI returned malformed JSON.")
    except Exception as e:
        print(f"Gemini API error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini processing error: {str(e)}")

# Brand Colors
shazam_gold = colors.HexColor('#d2a154')
shazam_dark = colors.HexColor('#0b1120')
slate_800 = colors.HexColor('#1e293b')
slate_900 = colors.HexColor('#0f172a')
text_white = colors.white
text_slate = colors.HexColor('#cbd5e1')

def draw_page_template(canvas_obj, doc):
    canvas_obj.saveState()
    # Fill background
    canvas_obj.setFillColor(shazam_dark)
    canvas_obj.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)
    
    # Page numbering
    canvas_obj.setFont("Helvetica", 9)
    canvas_obj.setFillColor(slate_800)
    canvas_obj.drawRightString(doc.pagesize[0] - 40, 20, f"Page {canvas_obj.getPageNumber()}")
    canvas_obj.drawString(40, 20, "Shazam Brain | Document Intelligence")
    canvas_obj.restoreState()

@router.post("/generate-report")
async def generate_analysis_report(
    data: Dict[str, Any],
    current_user: models.User = Depends(deps.get_current_active_user)
):
    """
    Generates a PDF report using reportlab, styled to match the Shazam Brain theme.
    Fixed table wrapping and enhanced professional layout.
    """
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=60
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'MainTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=shazam_gold,
        spaceAfter=5,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=shazam_gold,
        spaceBefore=20,
        spaceAfter=12,
        fontName='Helvetica-Bold',
        letterSpacing=1.5,
        textTransform='uppercase'
    )
    
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['BodyText'],
        fontSize=10,
        textColor=text_slate,
        spaceAfter=10,
        leading=15
    )

    finding_style = ParagraphStyle(
        'FindingText',
        parent=styles['BodyText'],
        fontSize=10,
        textColor=text_white,
        spaceAfter=10,
        leading=15
    )

    cell_style = ParagraphStyle(
        'TableCell',
        fontSize=9,
        textColor=text_white,
        leading=12,
        fontName='Helvetica'
    )

    header_cell_style = ParagraphStyle(
        'HeaderCell',
        fontSize=9,
        textColor=shazam_dark,
        fontName='Helvetica-Bold',
        alignment=1
    )

    # 1. Header Section
    elements.append(Paragraph("SHAZAM LEGAL CORE", title_style))
    elements.append(Paragraph("Automated Document Intelligence & Risk Mapping", body_style))
    elements.append(Spacer(1, 20))
    
    # 2. Document Details Panel
    file_name = data.get('filename', 'Unknown Document')
    overall_risk = data.get('overall_risk', 'Pending')
    
    doc_info = [
        [Paragraph("<b>METADATA KEY</b>", cell_style), Paragraph("<b>VALUE / IDENTIFIER</b>", cell_style)],
        [Paragraph("FILE NAME", cell_style), Paragraph(file_name, cell_style)],
        [Paragraph("CONTRACT TYPE", cell_style), Paragraph(data.get('contractType', 'General Review'), cell_style)],
        [Paragraph("RISK PROFILE", cell_style), Paragraph(overall_risk, cell_style)],
        [Paragraph("ANALYSIS ENGINE", cell_style), Paragraph("GEMINI 1.5 FLASH", cell_style)],
        [Paragraph("TIMESTAMP", cell_style), Paragraph(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), cell_style)]
    ]
    
    t = Table(doc_info, colWidths=[150, 350])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), slate_800),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#161b22')),
        ('BACKGROUND', (1, 1), (1, -1), colors.HexColor('#0d1117')),
        ('GRID', (0, 0), (-1, -1), 0.5, slate_800),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 15))
    
    # 3. Executive Summary
    elements.append(Paragraph("Executive Summary", heading_style))
    intro_text = data.get('executive_summary', "The Shazam AI Legal Brain has successfully ingested and cross-referenced the provided documents.")
    elements.append(Paragraph(intro_text, body_style))
    
    # 4. Data Visualizations
    elements.append(Paragraph("Risk Distribution & Metrics", heading_style))
    risk_dist = data.get('risk_distribution', {"low": 65, "medium": 25, "critical": 10})
    
    d1 = Drawing(200, 140)
    pc = Pie()
    pc.x, pc.y = 25, 10
    pc.width, pc.height = 120, 120
    pc.data = [risk_dist.get('low', 65), risk_dist.get('medium', 25), risk_dist.get('critical', 10)]
    pc.labels = ['Low', 'Medium', 'Critical']
    pc.slices[0].fillColor = colors.HexColor('#10b981')
    pc.slices[1].fillColor = shazam_gold
    pc.slices[2].fillColor = colors.HexColor('#ef4444')
    pc.slices.strokeColor = slate_900
    d1.add(pc)
    
    score_metrics = data.get('score_metrics', {"Data": 85, "IP": 92, "Compliance": 60, "Liability": 45})
    d2 = Drawing(250, 140)
    bc = VerticalBarChart()
    bc.x, bc.y = 35, 15
    bc.height, bc.width = 110, 170
    bc.data = [[float(v) for v in score_metrics.values()]]
    bc.categoryAxis.categoryNames = list(score_metrics.keys())
    bc.bars[0].fillColor = shazam_gold
    bc.valueAxis.valueMin, bc.valueAxis.valueMax = 0, 100
    bc.categoryAxis.labels.fillColor = text_slate
    bc.valueAxis.labels.fillColor = text_slate
    bc.categoryAxis.labels.fontSize = 8
    d2.add(bc)
    
    chart_table = Table([[d1, d2]], colWidths=[250, 250])
    elements.append(chart_table)
    elements.append(Spacer(1, 10))
    
    # 5. Critical Findings
    elements.append(Paragraph("Identified Risks & Ambiguities", heading_style))
    findings = data.get('critical_findings', []) or []
    for idx, finding in enumerate(findings):
        issue_title = finding.get('issue', f'Finding {idx+1}')
        desc = finding.get('description', '')
        elements.append(Paragraph(f"<b>{idx+1}. {issue_title}:</b> {desc}", finding_style))
        
    elements.append(Spacer(1, 15))
    
    # 6. Remediation Recommendations
    elements.append(Paragraph("AI Remediation Recommendations", heading_style))
    recs = data.get('recommendations', []) or []
    recommendations_data = [[
        Paragraph("<b>Section</b>", header_cell_style), 
        Paragraph("<b>Identified Issue</b>", header_cell_style), 
        Paragraph("<b>Suggested Rewrite / Action</b>", header_cell_style)
    ]]
    
    for rec in recs:
        recommendations_data.append([
            Paragraph(rec.get("section", "General"), cell_style),
            Paragraph(rec.get("issue", ""), cell_style),
            Paragraph(rec.get("recommendation", ""), cell_style)
        ])
    
    rt = Table(recommendations_data, colWidths=[90, 130, 280])
    rt.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), shazam_gold),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#161b22')),
        ('GRID', (0, 0), (-1, -1), 0.5, slate_800),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(rt)
    
    elements.append(Spacer(1, 40))
    elements.append(Paragraph("<i>This document was dynamically generated by Shazam Brain. It does not constitute formal legal counsel.</i>", ParagraphStyle('FooterStyle', parent=styles['Normal'], fontSize=9, textColor=slate_800, alignment=1)))

    doc.build(elements, onFirstPage=draw_page_template, onLaterPages=draw_page_template)
    
    buffer.seek(0)
    
    headers = {
        'Content-Disposition': 'attachment; filename="Shazam_Brain_Analysis_Report.pdf"'
    }
    
    return StreamingResponse(buffer, headers=headers, media_type="application/pdf")
