from fastapi import FastAPI
from dotenv import load_dotenv
import os
import database

# Load the secrets from the .env file
load_dotenv()

database.Base.metadata.create_all(bind=database.engine)

app = FastAPI()

# Just to prove it works, let's grab the URL and print it 
# (We will delete this print statement later for security!)
db_url = os.getenv("DATABASE_URL")
print("My Database URL is:", db_url)

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# A temporary list to act as our database
fake_question_db = [
    {"id": "qn-01", "topic": "Calculus", "text": "What is the derivative of x^2?"},
    {"id": "qn-02", "topic": "Algebra", "text": "Solve for x: 2x = 10"}
]

@app.get("/")
def read_root():
    return {"message": "Hello, World! The API is alive."}

# Our brand new endpoint!
@app.get("/questions")
def get_all_questions():
    return {"data": fake_question_db}

@app.get("/questions/{question_id}")
def get_single_question(question_id: str):
    for question in fake_question_db:
        if question.get("id") == question_id:
            return question
            
    # If the loop finishes and finds nothing:
    return {"error": "Question not found"}
@app.post("/questions")
def create_question(new_question: dict):
    # Add the new question to our fake database
    fake_question_db.append(new_question)
    
    return {"message": "Question added successfully!", "question": new_question}