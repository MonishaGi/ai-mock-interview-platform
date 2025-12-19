import React, { useState, useEffect } from 'react';
import { getInterview, exportInterviewJSON, exportInterviewPDF } from '../utils/api';

function Results({ interviewId, onBackToDashboard }) {
  const [interview, setInterview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedQuestion, setSelectedQuestion] = useState(0);
  const [exportingJSON, setExportingJSON] = useState(false);
  const [exportingPDF, setExportingPDF] = useState(false);

  useEffect(() => {
    loadInterview();
  }, [interviewId]);

  const loadInterview = async () => {
    try {
      const data = await getInterview(interviewId);
      setInterview(data);
    } catch (error) {
      console.error('Error loading interview:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleExportJSON = async () => {
    setExportingJSON(true);
    try {
      const blob = await exportInterviewJSON(interviewId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `interview_${interviewId}_export.json`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error exporting JSON:', error);
    } finally {
      setExportingJSON(false);
    }
  };

  const handleExportPDF = async () => {
    setExportingPDF(true);
    try {
      const blob = await exportInterviewPDF(interviewId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `interview_${interviewId}_report.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error exporting PDF:', error);
    } finally {
      setExportingPDF(false);
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return 'text-green-600 bg-green-100';
    if (score >= 60) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  const getScoreLabel = (score) => {
    if (score >= 80) return 'Excellent';
    if (score >= 60) return 'Good';
    return 'Needs Improvement';
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <svg className="animate-spin h-12 w-12 text-primary-600" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      </div>
    );
  }

  if (!interview) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-600">Interview not found</p>
        <button
          onClick={onBackToDashboard}
          className="mt-4 px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  const currentQuestion = interview.questions[selectedQuestion];
  const answeredQuestions = interview.questions.filter(q => q.score !== null);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">Interview Results</h1>
            <p className="text-gray-600">
              {interview.job_role} • {interview.interview_type}
            </p>
          </div>
          <div className="text-right">
            <div className="text-5xl font-bold text-primary-600 mb-1">
              {interview.average_score ? interview.average_score.toFixed(1) : 'N/A'}
            </div>
            <div className="text-sm text-gray-600">Average Score</div>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-3 gap-4">
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900">{answeredQuestions.length}</div>
            <div className="text-sm text-gray-600">Questions Answered</div>
          </div>
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900">
              {answeredQuestions.filter(q => q.score >= 80).length}
            </div>
            <div className="text-sm text-gray-600">Excellent Answers</div>
          </div>
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900">
              {answeredQuestions.filter(q => q.score < 60).length}
            </div>
            <div className="text-sm text-gray-600">Need Improvement</div>
          </div>
        </div>

        {/* Export Buttons */}
        <div className="mt-6 flex space-x-3">
          <button
            onClick={handleExportJSON}
            disabled={exportingJSON}
            className="flex-1 py-2 px-4 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition disabled:opacity-50 flex items-center justify-center"
          >
            {exportingJSON ? 'Exporting...' : 'Export as JSON'}
          </button>
          <button
            onClick={handleExportPDF}
            disabled={exportingPDF}
            className="flex-1 py-2 px-4 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition disabled:opacity-50 flex items-center justify-center"
          >
            {exportingPDF ? 'Exporting...' : 'Export as PDF'}
          </button>
          <button
            onClick={onBackToDashboard}
            className="flex-1 py-2 px-4 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition"
          >
            Back to Dashboard
          </button>
        </div>
      </div>

      {/* Question Navigation */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Questions</h2>
        <div className="grid grid-cols-5 gap-3">
          {interview.questions.map((q, index) => (
            <button
              key={q.id}
              onClick={() => setSelectedQuestion(index)}
              className={`p-3 rounded-lg font-medium transition ${
                selectedQuestion === index
                  ? 'bg-primary-600 text-white'
                  : q.score !== null
                  ? 'bg-gray-100 text-gray-900 hover:bg-gray-200'
                  : 'bg-gray-50 text-gray-400'
              }`}
            >
              <div className="text-xs mb-1">Q{index + 1}</div>
              {q.score !== null && (
                <div className="text-sm font-bold">{q.score.toFixed(0)}</div>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Question Detail */}
      {currentQuestion && currentQuestion.score !== null && (
        <div className="bg-white rounded-lg shadow-lg p-8">
          {/* Question */}
          <div className="mb-6">
            <div className="flex items-start justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900 flex-1">
                Question {selectedQuestion + 1}: {currentQuestion.question_text}
              </h3>
              <div className={`ml-4 px-4 py-2 rounded-lg font-bold text-2xl ${getScoreColor(currentQuestion.score)}`}>
                {currentQuestion.score.toFixed(0)}
              </div>
            </div>
            <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${getScoreColor(currentQuestion.score)}`}>
              {getScoreLabel(currentQuestion.score)}
            </span>
          </div>

          {/* Your Answer */}
          <div className="mb-6">
            <h4 className="font-semibold text-gray-900 mb-2">Your Answer:</h4>
            <div className="bg-gray-50 rounded-lg p-4">
              <p className="text-gray-700">{currentQuestion.user_answer}</p>
            </div>
          </div>

          {/* Ideal Answer */}
          <div className="mb-6">
            <h4 className="font-semibold text-gray-900 mb-2">Ideal Answer:</h4>
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <p className="text-gray-700">{currentQuestion.ideal_answer}</p>
            </div>
          </div>

          {/* Feedback */}
{currentQuestion.feedback && (
  <div>
    <h4 className="font-semibold text-gray-900 mb-3">Suggestions for Improvement:</h4>

    {(() => {
      // Safe parsing: handle both string or object
      let feedbackData = currentQuestion.feedback;
      if (typeof feedbackData === "string") {
        try {
          feedbackData = JSON.parse(feedbackData);
        } catch (err) {
          console.error("Invalid feedback JSON:", feedbackData);
          feedbackData = { suggestions: [] };
        }
      }

      return (
        <div className="space-y-3">
          {feedbackData.suggestions && feedbackData.suggestions.length > 0 ? (
            feedbackData.suggestions.map((suggestion, index) => (
              <div
                key={index}
                className="flex items-start bg-blue-50 border border-blue-200 rounded-lg p-4"
              >
                <div className="flex-shrink-0 w-8 h-8 bg-blue-500 text-white rounded-full flex items-center justify-center font-bold mr-3">
                  {index + 1}
                </div>
                <p className="text-gray-700 flex-1">{suggestion}</p>
              </div>
            ))
          ) : (
            <p className="text-gray-600 italic">No feedback suggestions available.</p>
          )}
        </div>
      );
    })()}
  </div>
)}




          {/* Navigation */}
          <div className="mt-8 flex justify-between">
            <button
              onClick={() => setSelectedQuestion(Math.max(0, selectedQuestion - 1))}
              disabled={selectedQuestion === 0}
              className="px-6 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              ← Previous
            </button>
            <button
              onClick={() => setSelectedQuestion(Math.min(interview.questions.length - 1, selectedQuestion + 1))}
              disabled={selectedQuestion === interview.questions.length - 1}
              className="px-6 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next →
            </button>
          </div>
        </div>
      )}

      {currentQuestion && currentQuestion.score === null && (
        <div className="bg-white rounded-lg shadow-lg p-8 text-center">
          <svg className="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="text-gray-600">This question was not answered</p>
        </div>
      )}
    </div>
  );
}

export default Results;



/*{/* Feedback }
{currentQuestion.feedback && (
  <div>
    <h4 className="font-semibold text-gray-900 mb-3">Suggestions for Improvement:</h4>
    <div className="space-y-3">
      {JSON.parse(currentQuestion.feedback).suggestions.map((suggestion, index) => (
        <div key={index} className="flex items-start bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex-shrink-0 w-8 h-8 bg-blue-500 text-white rounded-full flex items-center justify-center font-bold mr-3">
            {index + 1}
          </div>
          <p className="text-gray-700 flex-1">{suggestion}</p>
        </div>
      ))}
    </div>
  </div>
)}
*/