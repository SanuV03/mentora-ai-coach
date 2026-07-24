from sqlalchemy import Column, Integer, String, Text
from database import Base

class Student(Base):
    __tablename__ = "students"
    id = Column(String, primary_key=True, index=True) 
    name = Column(String, nullable=False)

class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    topic = Column(String, nullable=False) 
    difficulty = Column(Integer, nullable=False) # 1 = Easy, 2 = Medium, 3 = Hard
    question_text = Column(Text, nullable=False)
    correct_answer = Column(String, nullable=False) # The final answer for reference