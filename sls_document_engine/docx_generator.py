"""DOCX generation service for SLS Enterprise Document Engine."""
from __future__ import annotations
from pathlib import Path
from typing import Dict,Any
from .template_engine import render_docx_template
from .enterprise_document_engine import render_enterprise_docx

def generate_docx_from_template(template_path:str|Path,output_path:str|Path,data:Dict[str,Any],scenario_code:str)->Path:
    template=Path(template_path); output=Path(output_path); render_docx_template(template,output,data,scenario_code); return output

def generate_docx_with_report(template_path:str|Path,output_path:str|Path,data:Dict[str,Any],scenario_code:str):
    report=render_enterprise_docx(Path(template_path),Path(output_path),data,scenario_code)
    return Path(output_path),report.to_dict()
