"""
Export API Routes
Export data to Excel or PDF
"""

from fastapi import APIRouter
from fastapi.responses import FileResponse
import pandas as pd
import os

router = APIRouter()

@router.get("/excel")
async def export_excel():
    """Export recent sensor data to Excel"""
    # Mock export
    df = pd.DataFrame([{"time": "2026-07-04T10:00:00", "temp": 25, "hum": 60}])
    filepath = "export.xlsx"
    df.to_excel(filepath, index=False)
    
    return FileResponse(filepath, filename="orchid_data.xlsx")

@router.get("/pdf")
async def export_pdf():
    """Export weekly report to PDF"""
    # TODO: use fpdf2 to generate a proper PDF report
    return {"status": "info", "message": "PDF export not fully implemented yet"}
