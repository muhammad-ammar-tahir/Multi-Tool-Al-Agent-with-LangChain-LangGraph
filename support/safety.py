import re
import json
from .config import policy

def matches(text, patterns):
    return any(re.search(p,text,flags=re.I|re.S) for p in patterns)

def forbidden(text): return matches(text,policy()['forbidden_patterns'])
def suspicious(text): return matches(text,policy()['injection_patterns'])

def normalize_result(content):
    """ToolNode may serialize a dict or return a string for a tool exception."""
    if isinstance(content,dict): return content
    try:
        parsed=json.loads(content)
        if isinstance(parsed,dict): return parsed
    except (TypeError,ValueError): pass
    return {'ok':False,'error':'Tool returned an invalid result or failed validation.'}
