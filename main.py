from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from dotenv import load_dotenv
import database
import schemas
from typing import List
import subprocess
import os
from fastapi import HTTPException
from pydantic import BaseModel

load_dotenv()
database.Base.metadata.create_all(bind=database.engine)

app = FastAPI()

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- TOOL ENDPOINTS ---
@app.post("/tools", response_model=schemas.ToolResponse)
def create_tool(tool: schemas.ToolCreate, db: Session = Depends(get_db)):
    db_tool = database.Tool(**tool.model_dump())
    db.add(db_tool)
    db.commit()
    db.refresh(db_tool)
    return db_tool

# --- QUESTION ENDPOINTS ---
@app.post("/questions", response_model=schemas.QuestionResponse)
def create_question(question: schemas.QuestionCreate, db: Session = Depends(get_db)):
    # 1. Extract the raw question data
    question_data = question.model_dump(exclude={"tool_ids", "mistake_ids"})
    db_question = database.Question(**question_data)
    
    # 2. Link the Tools automatically
    if question.tool_ids:
        tools = db.query(database.Tool).filter(database.Tool.id.in_(question.tool_ids)).all()
        db_question.tools.extend(tools)
        
    # 3. Link the Mistakes automatically
    if question.mistake_ids:
        mistakes = db.query(database.Mistake).filter(database.Mistake.id.in_(question.mistake_ids)).all()
        db_question.mistakes.extend(mistakes)

    # 4. Save to Neon
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    
    return db_question

@app.get("/questions/{question_id}", response_model=schemas.QuestionResponse)
def get_single_question(question_id: str, db: Session = Depends(get_db)):
    question = db.query(database.Question).filter(database.Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question


# --- DEFINITION ENDPOINTS ---

@app.post("/definitions", response_model=schemas.DefinitionResponse)
def create_definition(definition: schemas.DefinitionCreate, db: Session = Depends(get_db)):
    db_definition = database.Definition(**definition.model_dump())
    db.add(db_definition)
    db.commit()
    db.refresh(db_definition)
    return db_definition

@app.get("/definitions", response_model=List[schemas.DefinitionResponse])
def get_all_definitions(db: Session = Depends(get_db)):
    return db.query(database.Definition).all()

@app.get("/definitions/{definition_id}", response_model=schemas.DefinitionResponse)
def get_single_definition(definition_id: str, db: Session = Depends(get_db)):
    definition = db.query(database.Definition).filter(database.Definition.id == definition_id).first()
    if not definition:
        raise HTTPException(status_code=404, detail="Definition not found")
    return definition

# --- MISTAKE ENDPOINTS ---

@app.post("/mistakes", response_model=schemas.MistakeResponse)
def create_mistake(mistake: schemas.MistakeCreate, db: Session = Depends(get_db)):
    db_mistake = database.Mistake(**mistake.model_dump())
    db.add(db_mistake)
    db.commit()
    db.refresh(db_mistake)
    return db_mistake

@app.get("/mistakes", response_model=List[schemas.MistakeResponse])
def get_all_mistakes(db: Session = Depends(get_db)):
    return db.query(database.Mistake).all()

@app.get("/mistakes/{mistake_id}", response_model=schemas.MistakeResponse)
def get_single_mistake(mistake_id: str, db: Session = Depends(get_db)):
    mistake = db.query(database.Mistake).filter(database.Mistake.id == mistake_id).first()
    if not mistake:
        raise HTTPException(status_code=404, detail="Mistake not found")
    return mistake

# --- MISSING GET ALL ENDPOINTS (For Tools and Questions) ---

@app.get("/tools", response_model=List[schemas.ToolResponse])
def get_all_tools(db: Session = Depends(get_db)):
    return db.query(database.Tool).all()

@app.get("/tools/{tool_id}", response_model=schemas.ToolResponse)
def get_single_tool(tool_id: str, db: Session = Depends(get_db)):
    tool = db.query(database.Tool).filter(database.Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")
    return tool

@app.get("/questions", response_model=List[schemas.QuestionResponse])
def get_all_questions(db: Session = Depends(get_db)):
    return db.query(database.Question).all()

# --- UPDATE (PUT) ENDPOINT ---
@app.put("/questions/{question_id}", response_model=schemas.QuestionResponse)
def update_question(question_id: str, question_update: schemas.QuestionUpdate, db: Session = Depends(get_db)):
    # 1. Find the existing question
    db_question = db.query(database.Question).filter(database.Question.id == question_id).first()
    if not db_question:
        raise HTTPException(status_code=404, detail="Question not found")

    # 2. Update the basic text fields
    update_data = question_update.model_dump(exclude_unset=True, exclude={"tool_ids", "mistake_ids"})
    for key, value in update_data.items():
        setattr(db_question, key, value)

    # 3. Update the Tool relationships if new ones were provided
    if question_update.tool_ids is not None:
        tools = db.query(database.Tool).filter(database.Tool.id.in_(question_update.tool_ids)).all()
        db_question.tools = tools # This overwrites the old links with the new ones

    # 4. Update the Mistake relationships if new ones were provided
    if question_update.mistake_ids is not None:
        mistakes = db.query(database.Mistake).filter(database.Mistake.id.in_(question_update.mistake_ids)).all()
        db_question.mistakes = mistakes

    # 5. Save the changes
    db.commit()
    db.refresh(db_question)
    return db_question

# --- DELETE ENDPOINT ---
@app.delete("/questions/{question_id}")
def delete_question(question_id: str, db: Session = Depends(get_db)):
    # 1. Find the exact question
    db_question = db.query(database.Question).filter(database.Question.id == question_id).first()
    if not db_question:
        raise HTTPException(status_code=404, detail="Question not found")

    # 2. Tell SQLAlchemy to delete it
    db.delete(db_question)
    db.commit()
    
    return {"message": f"Question {question_id} successfully deleted!"}

# Schema for the incoming raw Typst code
class PreviewRequest(BaseModel):
    typst_code: str

@app.post("/preview")
def render_preview(request: PreviewRequest):
    # 1. Wrap the user's math snippet in your global Hebrew/RTL rules
    full_typst_code = f"""
#set text(lang: "he", dir: rtl, font: ("David Libre", "Noto Sans Hebrew"), size: 14pt)
#set page(width: auto, height: auto, margin: 10pt) // Auto-sizes the "canvas" to the math

{request.typst_code}
"""
    
    typ_filename = "temp_preview.typ"
    svg_filename = "temp_preview.svg"

    # 2. Write the code to a temporary file
    with open(typ_filename, "w", encoding="utf-8") as f:
        f.write(full_typst_code)

    # 3. Compile to SVG using the Typst CLI
    try:
        subprocess.run(
            ["typst", "compile", "--format", "svg", typ_filename, svg_filename],
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        if os.path.exists(typ_filename): os.remove(typ_filename)
        raise HTTPException(status_code=400, detail=f"Typst Syntax Error: {e.stderr}")

    # 4. Read the generated SVG file
    with open(svg_filename, "r", encoding="utf-8") as f:
        svg_content = f.read()

    # 5. Clean up temp files
    os.remove(typ_filename)
    os.remove(svg_filename)

    # Return the raw SVG string
    return {"svg": svg_content}