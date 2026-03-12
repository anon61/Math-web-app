import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
from sqlalchemy import Column, String

load_dotenv()
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")

if SQLALCHEMY_DATABASE_URL is None:
    raise ValueError("Database URL is missing! Check your .env file.")

# The Engine is the physical connection to the PostgreSQL database
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# The Session Local is like a waiting room for database conversations
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# The Base is a blank blueprint. We will use it to design our database tables!
Base = declarative_base()

class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True)
    topic = Column(String)
    text = Column(String)