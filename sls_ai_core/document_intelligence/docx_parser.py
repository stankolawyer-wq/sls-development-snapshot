from dataclasses import dataclass
from pathlib import Path
from docx import Document
from docx.table import _Cell

@dataclass
class Segment:
    id: str
    text: str
    paragraph: object

@dataclass
class ParsedDOCX:
    document: object
    segments: list

def _walk(container):
    for p in container.paragraphs: yield p
    for table in container.tables:
        for row in table.rows:
            for cell in row.cells: yield from _walk(cell)

def parse_docx(path):
    path=Path(path)
    if not path.exists() or path.suffix.lower()!='.docx': raise ValueError('Потрібен DOCX-файл.')
    doc=Document(str(path)); segments=[]; n=0
    for p in _walk(doc):
        if p.text and p.text.strip(): n+=1; segments.append(Segment(f'body:{n}',p.text,p))
    return ParsedDOCX(doc,segments)

def payload(parsed,max_chars=120000):
    rows=[]; used=0
    for s in parsed.segments:
        size=len(s.id)+len(s.text)
        if rows and used+size>max_chars: break
        rows.append({'id':s.id,'text':s.text}); used+=size
    return rows
