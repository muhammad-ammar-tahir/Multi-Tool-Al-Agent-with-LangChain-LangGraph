from pathlib import Path
import json
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')

class Settings(BaseModel):
    model: str = 'mock'
    openai_model: str = 'gpt-4.1-mini'
    max_turns: int = Field(default=4, ge=1, le=4)
    recursion_limit: int = Field(default=24, ge=2, le=100)
    model_timeout: float = Field(default=20, gt=0, le=120)
    host: str = '127.0.0.1'
    port: int = Field(default=8000, ge=1, le=65535)

def settings() -> Settings:
    return Settings(model=os.getenv('AGENT_MODEL','mock'), openai_model=os.getenv('OPENAI_MODEL','gpt-4.1-mini'), max_turns=os.getenv('MAX_MODEL_TURNS',4), recursion_limit=os.getenv('GRAPH_RECURSION_LIMIT',24), model_timeout=os.getenv('MODEL_TIMEOUT',20), host=os.getenv('HOST','127.0.0.1'), port=os.getenv('PORT',8000))

def read_json(name: str):
    return json.loads((ROOT / 'data' / name).read_text(encoding='utf-8'))

def policy():
    return read_json('policy.json')
