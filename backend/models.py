from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    interviews = db.relationship('Interview', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'created_at': self.created_at.isoformat()
        }

class Interview(db.Model):
    __tablename__ = 'interviews'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    interview_type = db.Column(db.String(50), nullable=False)  # Technical, HR, Behavioral
    job_role = db.Column(db.String(200), nullable=False)
    job_description = db.Column(db.Text)
    status = db.Column(db.String(20), default='in_progress')  # in_progress, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    average_score = db.Column(db.Float)
    
    questions = db.relationship('Question', backref='interview', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self, include_questions=False):
        data = {
            'id': self.id,
            'interview_type': self.interview_type,
            'job_role': self.job_role,
            'job_description': self.job_description,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'average_score': self.average_score,
            'total_questions': len(self.questions)
        }
        if include_questions:
            data['questions'] = [q.to_dict() for q in self.questions]
        return data

class Question(db.Model):
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey('interviews.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    question_number = db.Column(db.Integer, nullable=False)
    ideal_answer = db.Column(db.Text)
    user_answer = db.Column(db.Text)
    audio_path = db.Column(db.String(500))
    score = db.Column(db.Float)
    feedback = db.Column(db.Text)  # JSON string
    answered_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'question_number': self.question_number,
            'question_text': self.question_text,
            'ideal_answer': self.ideal_answer,
            'user_answer': self.user_answer,
            'audio_path': self.audio_path,
            'score': self.score,
            'feedback': json.loads(self.feedback) if self.feedback else None,
            'answered_at': self.answered_at.isoformat() if self.answered_at else None
        }