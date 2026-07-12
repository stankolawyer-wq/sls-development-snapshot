DOCUMENT_ANALYSIS_SCHEMA = {
 "type":"object","properties":{
  "document":{"type":"object","properties":{"title":{"type":"string"},"type_code":{"type":"string"},"type_label":{"type":"string"},"category":{"type":"string"},"summary":{"type":"string"},"confidence":{"type":"number"}},"required":["title","type_code","type_label","category","summary","confidence"],"additionalProperties":False},
  "variables":{"type":"array","items":{"type":"object","properties":{"segment_id":{"type":"string"},"exact_text":{"type":"string"},"marker":{"type":"string"},"label":{"type":"string"},"group":{"type":"string"},"field_type":{"type":"string"},"source_type":{"type":"string","enum":["sls","manual","computed"]},"source_path":{"type":"string"},"required":{"type":"boolean"},"confidence":{"type":"number"},"rationale":{"type":"string"}},"required":["segment_id","exact_text","marker","label","group","field_type","source_type","source_path","required","confidence","rationale"],"additionalProperties":False}},
  "warnings":{"type":"array","items":{"type":"string"}}
 },"required":["document","variables","warnings"],"additionalProperties":False}
