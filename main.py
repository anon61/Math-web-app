import uuid
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from dotenv import load_dotenv
import database
import schemas
from typing import List
import subprocess
import os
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

# --- HELPER: FILE CLEANUP ---
def cleanup_worksheet_files(*filepaths):
    """Deletes temporary files after the response is sent."""
    for filepath in filepaths:
        if os.path.exists(filepath):
            os.remove(filepath)

# --- WORKSHEET GENERATION ENDPOINT ---
@app.post("/generate-worksheet")
def generate_worksheet(
    request: schemas.WorksheetRequest, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db)
):
    # 1. Fetch the exact questions from PostgreSQL
    questions = db.query(database.Question).filter(database.Question.id.in_(request.question_ids)).all()
    if not questions:
        raise HTTPException(status_code=404, detail="None of the selected questions were found in the database.")

# 2. Build the Typst file string
    typst_code = f"""
#set page(paper: "a4", margin: 2cm)
#set text(lang: "he", dir: rtl, font: ("David Libre", "Noto Sans Hebrew"), size: 12pt)
#set math.equation(numbering: "(1)", number-align: end)

#align(center)[#text(size: 20pt, weight: "bold")[{request.title}]]
#v(1cm)

#let worksheet-question(topic, given, to-prove) = [
  = #topic
  #v(0.5em)
  
  // A grid keeps the Hebrew labels and the math content cleanly separated
  #grid(
    columns: (auto, 1fr),
    gutter: 0.5em,
    [*נתון:*], 
    [#align(right)[#text(dir: ltr)[#given]]],
    [*צריך להוכיח:*], 
    [#align(right)[#text(dir: ltr)[#to-prove]]]
  )
  
  #v(1em)
  // Responsive answer box taking up the remainder of the page
  #rect(width: 100%, height: 80%, stroke: 1pt + black)[]
  
  // Enforce one question per page
  #pagebreak()
]
"""

    # 3. Inject the question data into the Typst string
    for q in questions:
        # Wrap database content in brackets to pass as content blocks
        topic = f"[{q.topic}]" if q.topic is not None else "[שאלה כללית]"
        given = f"[{q.given}]" if q.given is not None else "[]"
        to_prove = f"[{q.to_prove}]" if q.to_prove is not None else "[]"
        
        typst_code += f"\n#worksheet-question({topic}, {given}, {to_prove})"

    # 4. Generate unique filenames
    unique_id = uuid.uuid4().hex
    typ_filename = f"worksheet_{unique_id}.typ"
    pdf_filename = f"worksheet_{unique_id}.pdf"

    # 5. Write the Typst code to the temporary file
    with open(typ_filename, "w", encoding="utf-8") as f:
        f.write(typst_code)

    # 6. Compile the PDF using the Typst CLI
    try:
        subprocess.run(
            ["typst", "compile", typ_filename, pdf_filename],
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        cleanup_worksheet_files(typ_filename)
        raise HTTPException(status_code=400, detail=f"Typst PDF compilation failed: {e.stderr}")

    # 7. Schedule the cleanup of BOTH files
    background_tasks.add_task(cleanup_worksheet_files, typ_filename, pdf_filename)

    # 8. Return the compiled PDF
    return FileResponse(
        path=pdf_filename, 
        filename=f"{request.title}.pdf", 
        media_type="application/pdf"
    )