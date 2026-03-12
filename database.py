import os
from sqlalchemy import create_engine, Column, String, Integer, JSON, ForeignKey, Table
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from dotenv import load_dotenv

load_dotenv()
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")

if SQLALCHEMY_DATABASE_URL is None:
    raise ValueError("Database URL is missing! Check your .env file.")

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- ASSOCIATION TABLES (The "Links" between your data) ---
# This allows a Question to have many Tools, and a Tool to belong to many Questions
question_tool_link = Table(
    "question_tool_link",
    Base.metadata,
    Column("question_id", String, ForeignKey("questions.id"), primary_key=True),
    Column("tool_id", String, ForeignKey("tools.id"), primary_key=True)
)

question_mistake_link = Table(
    "question_mistake_link",
    Base.metadata,
    Column("question_id", String, ForeignKey("questions.id"), primary_key=True),
    Column("mistake_id", String, ForeignKey("mistakes.id"), primary_key=True)
)

# --- CORE KNOWLEDGE TABLES ---

class Definition(Base):
    __tablename__ = "definitions"
    id = Column(String, primary_key=True)
    term = Column(String, nullable=False)
    content = Column(String, nullable=False)

class Tool(Base):
    __tablename__ = "tools"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    short_name = Column(String)
    statement = Column(String, nullable=False)
    
    # The reverse relationship back to questions
    questions = relationship("Question", secondary=question_tool_link, back_populates="tools")

class Mistake(Base):
    __tablename__ = "mistakes"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    severity = Column(String) # e.g., "Critical", "Minor"
    remedy = Column(String)

    questions = relationship("Question", secondary=question_mistake_link, back_populates="mistakes")

class Question(Base):
    __tablename__ = "questions"
    id = Column(String, primary_key=True)
    topic = Column(String)
    year = Column(Integer)
    lecturer = Column(String)
    
    # Core Content
    given = Column(String)
    to_prove = Column(String)
    hint = Column(String)
    
    # PostgreSQL handles JSON natively! We can store the list of answer steps here.
    answer_steps = Column(JSON) 
    
    # --- RELATIONSHIPS ---
    # This automatically fetches the full Tool and Mistake objects when you load a Question
    tools = relationship("Tool", secondary=question_tool_link, back_populates="questions")
    mistakes = relationship("Mistake", secondary=question_mistake_link, back_populates="questions")