from flask import Blueprint, request, jsonify, send_file
from models import db, Interview, Question
from utils.llm_handler import llm_handler
from utils.whisper_handler import whisper_handler
from utils.evaluator import evaluator
from utils.pdf_parser import extract_text_from_pdf
from datetime import datetime
from werkzeug.utils import secure_filename
import os
import json
import logging
import config

logger = logging.getLogger(__name__)

interview_bp = Blueprint('interview', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'webm', 'wav', 'mp3', 'ogg'}

def allowed_file(filename, extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in extensions

@interview_bp.route('/create', methods=['POST'])
def create_interview():
    """Create a new interview session"""
    try:
        user_id = request.form.get('user_id')
        interview_type = request.form.get('interview_type')
        job_role = request.form.get('job_role')
        job_description_text = request.form.get('job_description', '')
        
        # Validation
        if not user_id or not interview_type or not job_role:
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Handle PDF upload if provided
        if 'job_description_file' in request.files:
            file = request.files['job_description_file']
            if file and file.filename and allowed_file(file.filename, {'pdf'}):
                filename = secure_filename(f"{user_id}_{datetime.now().timestamp()}_jd.pdf")
                filepath = os.path.join(config.UPLOAD_FOLDER, filename)
                file.save(filepath)
                
                # Extract text from PDF
                extracted_text = extract_text_from_pdf(filepath)
                if extracted_text:
                    job_description_text = extracted_text
                
                # Clean up PDF after extraction
                os.remove(filepath)
        
        # Create interview record
        interview = Interview(
            user_id=user_id,
            interview_type=interview_type,
            job_role=job_role,
            job_description=job_description_text,
            status='in_progress'
        )
        db.session.add(interview)
        db.session.commit()
        
        # Generate questions using LLM
        logger.info(f"Generating questions for interview {interview.id}")
        questions = llm_handler.generate_questions(
            job_role=job_role,
            job_description=job_description_text,
            interview_type=interview_type,
            num_questions=10
        )
        
        # Create question records
        for idx, question_text in enumerate(questions, 1):
            question = Question(
                interview_id=interview.id,
                question_text=question_text,
                question_number=idx
            )
            db.session.add(question)
        
        db.session.commit()
        
        logger.info(f"Created interview {interview.id} with {len(questions)} questions")
        
        return jsonify({
            'message': 'Interview created successfully',
            'interview': interview.to_dict(include_questions=True)
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating interview: {e}")
        db.session.rollback()
        return jsonify({'error': 'Failed to create interview'}), 500

@interview_bp.route('/<int:interview_id>', methods=['GET'])
def get_interview(interview_id):
    """Get interview details"""
    try:
        interview = Interview.query.get(interview_id)
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        return jsonify(interview.to_dict(include_questions=True)), 200
        
    except Exception as e:
        logger.error(f"Error fetching interview: {e}")
        return jsonify({'error': 'Failed to fetch interview'}), 500

@interview_bp.route('/<int:interview_id>/answer', methods=['POST'])
def submit_answer(interview_id):
    """Submit answer for a question"""
    try:
        question_id = request.form.get('question_id')
        
        if not question_id:
            return jsonify({'error': 'Missing question_id'}), 400
        
        question = Question.query.get(question_id)
        if not question or question.interview_id != interview_id:
            return jsonify({'error': 'Question not found'}), 404
        
        # Handle audio file
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        if not audio_file or not audio_file.filename:
            return jsonify({'error': 'Invalid audio file'}), 400
        
        # Save audio file
        filename = secure_filename(f"q{question_id}_{datetime.now().timestamp()}.webm")
        audio_path = os.path.join(config.UPLOAD_FOLDER, filename)
        audio_file.save(audio_path)
        
        # Transcribe audio
        logger.info(f"Transcribing audio for question {question_id}")
        transcription = whisper_handler.transcribe(audio_path)
        
        # Generate ideal answer if not already generated
        if not question.ideal_answer:
            logger.info(f"Generating ideal answer for question {question_id}")
            interview = Interview.query.get(interview_id)
            question.ideal_answer = llm_handler.generate_ideal_answer(
                question=question.question_text,
                job_role=interview.job_role,
                job_description=interview.job_description
            )
        
        # Evaluate answer
        logger.info(f"Evaluating answer for question {question_id}")
        evaluation = evaluator.evaluate_answer(transcription, question.ideal_answer)
        score = evaluation.get('score', 0.0)
        
        # Prefer evaluator feedback if present (saves LLM calls)
        feedback_points = evaluation.get('feedback')
        if not feedback_points:
            try:
                logger.info(f"Generating LLM feedback for question {question_id}")
                feedback_points = llm_handler.generate_feedback(
                    question=question.question_text,
                    user_answer=transcription,
                    ideal_answer=question.ideal_answer,
                    score=score
                )
                # ensure list of strings and at least 3 items
                if not isinstance(feedback_points, list):
                    feedback_points = [str(feedback_points)]
            except Exception as e:
                logger.error(f"LLM feedback generation failed: {e}")
                # fallback: convert evaluator metrics into simple suggestions
                feedback_points = [
                    "Provide more specific examples relevant to the question.",
                    "Structure your answers using Situation, Task, Action, Result (STAR).",
                    "Practice speaking slightly longer to fully explain your approach."
                ]
        
        # ensure exactly 3 unique suggestions (deduplicate)
        seen = []
        deduped = []
        for s in feedback_points:
            s = (s or "").strip()
            if s and s not in seen:
                seen.append(s)
                deduped.append(s)
            if len(deduped) >= 3:
                break
        # if still less than 3, pad with defaults
        while len(deduped) < 3:
            deduped.append("Continue practicing to improve your interview skills.")
        
        feedback = {
            'score': score,
            'suggestions': deduped,
            'metrics': evaluation.get('metrics', {}),
            'similarity': evaluation.get('similarity', 0.0)
        }
        
        # Update question record
        question.user_answer = transcription
        question.audio_path = audio_path
        question.score = score
        question.feedback = json.dumps(feedback)
        question.answered_at = datetime.utcnow()
        
        db.session.commit()
        
        logger.info(f"Answer submitted for question {question_id}, score: {score}")
        
        return jsonify({
            'message': 'Answer submitted successfully',
            'question': question.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Error submitting answer: {e}")
        db.session.rollback()
        return jsonify({'error': 'Failed to submit answer'}), 500


@interview_bp.route('/<int:interview_id>/complete', methods=['POST'])
def complete_interview(interview_id):
    """Mark interview as completed and calculate final score"""
    try:
        interview = Interview.query.get(interview_id)
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        # Calculate average score
        questions = Question.query.filter_by(interview_id=interview_id).all()
        answered_questions = [q for q in questions if q.score is not None]
        
        if answered_questions:
            avg_score = sum(q.score for q in answered_questions) / len(answered_questions)
            interview.average_score = round(avg_score, 2)
        else:
            interview.average_score = 0.0
        
        interview.status = 'completed'
        interview.completed_at = datetime.utcnow()
        db.session.commit()
        
        logger.info(f"Interview {interview_id} completed with average score: {interview.average_score}")
        
        return jsonify({
            'message': 'Interview completed',
            'interview': interview.to_dict(include_questions=True)
        }), 200
        
    except Exception as e:
        logger.error(f"Error completing interview: {e}")
        db.session.rollback()
        return jsonify({'error': 'Failed to complete interview'}), 500

@interview_bp.route('/<int:interview_id>/export/json', methods=['GET'])
def export_json(interview_id):
    """Export interview results as JSON"""
    try:
        interview = Interview.query.get(interview_id)
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        data = interview.to_dict(include_questions=True)
        
        # Create JSON file
        filename = f"interview_{interview_id}_export.json"
        filepath = os.path.join(config.UPLOAD_FOLDER, filename)
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        logger.error(f"Error exporting JSON: {e}")
        return jsonify({'error': 'Failed to export'}), 500

@interview_bp.route('/<int:interview_id>/export/pdf', methods=['GET'])
def export_pdf(interview_id):
    """Export interview results as PDF"""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        
        interview = Interview.query.get(interview_id)
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        # Create PDF
        filename = f"interview_{interview_id}_report.pdf"
        filepath = os.path.join(config.UPLOAD_FOLDER, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=30
        )
        story.append(Paragraph("Interview Report", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Interview details
        details = [
            ["Job Role:", interview.job_role],
            ["Interview Type:", interview.interview_type],
            ["Date:", interview.created_at.strftime("%Y-%m-%d %H:%M")],
            ["Average Score:", f"{interview.average_score:.1f}/100" if interview.average_score else "N/A"]
        ]
        
        details_table = Table(details, colWidths=[2*inch, 4*inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.grey),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(details_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Questions and answers
        questions = Question.query.filter_by(interview_id=interview_id).order_by(Question.question_number).all()
        
        for q in questions:
            # Question header
            story.append(Paragraph(f"<b>Question {q.question_number}:</b> {q.question_text}", styles['Heading2']))
            story.append(Spacer(1, 0.1*inch))
            
            if q.score is not None:
                # Score
                score_text = f"<b>Score:</b> {q.score:.1f}/100"
                story.append(Paragraph(score_text, styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
                
                # User answer
                story.append(Paragraph("<b>Your Answer:</b>", styles['Normal']))
                story.append(Paragraph(q.user_answer or "No answer provided", styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
                
                # Ideal answer
                story.append(Paragraph("<b>Ideal Answer:</b>", styles['Normal']))
                story.append(Paragraph(q.ideal_answer or "N/A", styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
                
                # Feedback
                if q.feedback:
                    feedback_data = json.loads(q.feedback)
                    story.append(Paragraph("<b>Suggestions:</b>", styles['Normal']))
                    for suggestion in feedback_data.get('suggestions', []):
                        story.append(Paragraph(f"• {suggestion}", styles['Normal']))
            else:
                story.append(Paragraph("<i>Not answered</i>", styles['Italic']))
            
            story.append(Spacer(1, 0.3*inch))
        
        # Build PDF
        doc.build(story)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        logger.error(f"Error exporting PDF: {e}")
        return jsonify({'error': 'Failed to export PDF'}), 500