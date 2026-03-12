from pydantic import BaseModel
from typing import List, Optional, Dict, Any

# --- DEFINITION SCHEMAS ---
class DefinitionBase(BaseModel):
    term: str
    content: str

class DefinitionCreate(DefinitionBase):
    id: str

class DefinitionResponse(DefinitionBase):
    id: str
    class Config:
        from_attributes = True

# --- TOOL SCHEMAS ---
class ToolBase(BaseModel):
    name: str
    short_name: Optional[str] = None
    statement: str

class ToolCreate(ToolBase):
    id: str

class ToolResponse(ToolBase):
    id: str
    class Config:
        from_attributes = True

# --- MISTAKE SCHEMAS ---
class MistakeBase(BaseModel):
    name: str
    description: str
    severity: Optional[str] = None
    remedy: Optional[str] = None

class MistakeCreate(MistakeBase):
    id: str

class MistakeResponse(MistakeBase):
    id: str
    class Config:
        from_attributes = True

# --- QUESTION SCHEMAS ---
class QuestionBase(BaseModel):
    topic: Optional[str] = None
    year: Optional[int] = None
    lecturer: Optional[str] = None
    given: Optional[str] = None
    to_prove: Optional[str] = None
    hint: Optional[str] = None
    answer_steps: Optional[List[Dict[str, Any]]] = None # Accepts your JSON steps

class QuestionCreate(QuestionBase):
    id: str
    # When creating a question, we just pass the IDs of the linked tools/mistakes
    tool_ids: Optional[List[str]] = []
    mistake_ids: Optional[List[str]] = []

class QuestionResponse(QuestionBase):
    id: str
    # When returning a question, we return the full nested objects!
    tools: List[ToolResponse] = []
    mistakes: List[MistakeResponse] = []
    
    class Config:
        from_attributes = True

class QuestionUpdate(BaseModel):
    topic: Optional[str] = None
    year: Optional[int] = None
    lecturer: Optional[str] = None
    given: Optional[str] = None
    to_prove: Optional[str] = None
    hint: Optional[str] = None
    answer_steps: Optional[List[Dict[str, Any]]] = None
    tool_ids: Optional[List[str]] = None
    mistake_ids: Optional[List[str]] = None

class WorksheetRequest(BaseModel):
    title: str
    question_ids: List[str]