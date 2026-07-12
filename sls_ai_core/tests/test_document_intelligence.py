import tempfile
from pathlib import Path
from django.test import TestCase
from docx import Document
from sls_ai_core.document_intelligence.pipeline import document_intelligence_pipeline
class PipelineTest(TestCase):
 def test_mock(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x.docx';doc=Document();doc.add_paragraph('Справа № 444/2147/26');doc.save(p);a=document_intelligence_pipeline.analyze(p,'mock');self.assertEqual(a['_provider']['provider'],'mock');self.assertTrue(a['variables'])
