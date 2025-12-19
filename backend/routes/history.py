from flask import Blueprint, request, jsonify
from models import db, Interview, Question
from sqlalchemy import func
import logging

logger = logging.getLogger(__name__)

history_bp = Blueprint('history', __name__)

@history_bp.route('/user/<int:user_id>', methods=['GET'])
def get_user_history(user_id):
    """Get interview history for a user"""
    try:
        interviews = Interview.query.filter_by(user_id=user_id)\
            .order_by(Interview.created_at.desc()).all()
        
        history = [interview.to_dict() for interview in interviews]
        
        return jsonify({
            'history': history,
            'total': len(history)
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        return jsonify({'error': 'Failed to fetch history'}), 500

@history_bp.route('/user/<int:user_id>/stats', methods=['GET'])
def get_user_stats(user_id):
    """Get statistics for a user"""
    try:
        # Get all completed interviews
        completed = Interview.query.filter_by(
            user_id=user_id,
            status='completed'
        ).all()
        
        if not completed:
            return jsonify({
                'total_interviews': 0,
                'average_score': 0,
                'scores_by_type': {},
                'score_trend': []
            }), 200
        
        # Calculate statistics
        total_interviews = len(completed)
        avg_score = sum(i.average_score for i in completed if i.average_score) / total_interviews
        
        # Scores by type
        scores_by_type = {}
        for interview in completed:
            itype = interview.interview_type
            if itype not in scores_by_type:
                scores_by_type[itype] = []
            if interview.average_score:
                scores_by_type[itype].append(interview.average_score)
        
        # Average by type
        avg_by_type = {
            itype: sum(scores) / len(scores)
            for itype, scores in scores_by_type.items()
        }
        
        # Score trend (last 10 interviews)
        score_trend = [
            {
                'interview_id': i.id,
                'date': i.created_at.isoformat(),
                'score': i.average_score,
                'type': i.interview_type
            }
            for i in sorted(completed, key=lambda x: x.created_at)[-10:]
        ]
        
        return jsonify({
            'total_interviews': total_interviews,
            'average_score': round(avg_score, 2),
            'scores_by_type': avg_by_type,
            'score_trend': score_trend
        }), 200
        
    except Exception as e:
        logger.error(f"Error calculating stats: {e}")
        return jsonify({'error': 'Failed to calculate statistics'}), 500

@history_bp.route('/interview/<int:interview_id>/delete', methods=['DELETE'])
def delete_interview(interview_id):
    """Delete an interview"""
    try:
        interview = Interview.query.get(interview_id)
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        # Delete associated audio files
        questions = Question.query.filter_by(interview_id=interview_id).all()
        for question in questions:
            if question.audio_path and os.path.exists(question.audio_path):
                try:
                    os.remove(question.audio_path)
                except Exception as e:
                    logger.warning(f"Could not delete audio file: {e}")
        
        db.session.delete(interview)
        db.session.commit()
        
        logger.info(f"Deleted interview {interview_id}")
        
        return jsonify({'message': 'Interview deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Error deleting interview: {e}")
        db.session.rollback()
        return jsonify({'error': 'Failed to delete interview'}), 500