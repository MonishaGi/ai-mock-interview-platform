import React, { useState, useEffect } from 'react';
import { getUserStats } from '../utils/api';
import Card from './ui/Card';
import PrimaryButton from './ui/PrimaryButton';
import { PlusCircle } from 'lucide-react';
import { motion } from 'framer-motion';

function Dashboard({ user, onStartInterview, onViewHistory, onViewSettings }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id]);

  const loadStats = async () => {
    setLoading(true);
    try {
      const data = await getUserStats(user.id);
      setStats(data);
    } catch (error) {
      console.error('Error loading stats:', error);
    } finally {
      setLoading(false);
    }
  };

  // Safe getters
  const totalInterviews = stats?.total_interviews ?? 0;
  const averageScore = typeof stats?.average_score === 'number' ? stats.average_score : null;
  const scoresByType = stats?.scores_by_type || {};
  const bestCategory =
    scoresByType && Object.keys(scoresByType).length > 0
      ? Object.entries(scoresByType).reduce((a, b) => (a[1] > b[1] ? a : b))[0]
      : '—';

  const shortName = user?.name ? user.name.split(' ')[0] : (user?.email || '').split('@')[0];

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div className="bg-white rounded-xl shadow-soft p-6 flex items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-primary-600 to-primary-700 text-white flex items-center justify-center text-lg font-semibold shadow-md">
            {shortName?.[0]?.toUpperCase() || 'U'}
          </div>
          <div>
            <h2 className="text-2xl font-semibold text-gray-900">
              Welcome back, {shortName || user.email} 👋
            </h2>
            <p className="text-sm text-gray-500 mt-1">Ready to sharpen your interview skills today?</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={onViewHistory}
            className="px-4 py-2 rounded-lg border border-gray-200 bg-white hover:shadow-sm text-sm text-gray-700 transition-transform transform hover:-translate-y-0.5"
          >
            View History
          </button>

          <button
            onClick={onViewSettings}
            className="px-4 py-2 rounded-lg border border-transparent bg-primary-600 text-white text-sm hover:bg-primary-700 shadow-md transition-transform transform hover:-translate-y-0.5"
          >
            Settings
          </button>
        </div>
      </div>

      {/* Stats Overview */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-28 bg-white rounded-xl animate-pulse" />
          ))}
        </div>
      ) : totalInterviews > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-xl shadow-soft p-6 flex items-center gap-4 hover:shadow-lg transition transform hover:-translate-y-0.5">
            <div className="p-3 rounded-lg bg-primary-50">
              <svg className="w-7 h-7 text-primary-600" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 12h6m-6 4h6M7 21h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            </div>
            <div className="flex-1">
              <div className="text-sm text-gray-500">Total Interviews</div>
              <div className="text-2xl font-bold text-gray-900 mt-1">{totalInterviews}</div>
              <div className="text-xs text-gray-400 mt-1">Since you started using Mock Interview</div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-soft p-6 flex items-center gap-4 hover:shadow-lg transition transform hover:-translate-y-0.5">
            <div className="p-3 rounded-lg bg-green-50">
              <svg className="w-7 h-7 text-green-600" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M12 8v8m0-8L8 12m4-4l4 4M4 20h16" />
              </svg>
            </div>
            <div className="flex-1">
              <div className="text-sm text-gray-500">Average Score</div>
              <div className="text-2xl font-bold text-gray-900 mt-1">
                {averageScore !== null ? averageScore.toFixed(1) : 'N/A'}
              </div>
              <div className="text-xs text-gray-400 mt-1">{averageScore !== null ? 'Keep improving — small wins add up' : 'No scores yet'}</div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-soft p-6 flex items-center gap-4 hover:shadow-lg transition transform hover:-translate-y-0.5">
            <div className="p-3 rounded-lg bg-yellow-50">
              <svg className="w-7 h-7 text-yellow-600" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M12 2l3 7h7l-5.5 4 2 7L12 17l-6.5 3 2-7L2 9h7l3-7z" />
              </svg>
            </div>
            <div className="flex-1">
              <div className="text-sm text-gray-500">Best Category</div>
              <div className="text-2xl font-bold text-gray-900 mt-1">{bestCategory}</div>
              <div className="text-xs text-gray-400 mt-1">Area where you score strongest</div>
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-soft p-8 text-center">
          <h3 className="text-lg font-semibold text-gray-900">No interviews yet</h3>
          <p className="text-sm text-gray-500 mt-2">Create your first mock interview to see stats and progress here.</p>
          <div className="mt-4 flex justify-center gap-3">
            <button
              onClick={onStartInterview}
              className="px-5 py-2 bg-primary-600 text-white rounded-lg shadow-md hover:bg-primary-700 transition"
            >
              Start First Interview
            </button>
            <button
              onClick={onViewSettings}
              className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50 transition"
            >
              Explore Settings
            </button>
          </div>
        </div>
      )}

      {/* Quick Actions (REPLACED) */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
        <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }} className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="flex flex-col items-start justify-between">
            <div>
              <div className="text-sm text-gray-500">Start</div>
              <h3 className="text-xl font-semibold mt-2">New Interview</h3>
              <p className="text-xs text-gray-400 mt-1">AI-generated personalized questions</p>
            </div>
            <PrimaryButton onClick={onStartInterview} className="mt-4">
              <PlusCircle className="w-4 h-4" /> Start
            </PrimaryButton>
          </Card>

          <Card className="flex flex-col items-start justify-between">
            <div>
              <div className="text-sm text-gray-500">Review</div>
              <h3 className="text-xl font-semibold mt-2">History</h3>
              <p className="text-xs text-gray-400 mt-1">See past interviews & progress</p>
            </div>
            <PrimaryButton onClick={onViewHistory} className="mt-4 bg-gray-800">
              View History
            </PrimaryButton>
          </Card>

          <Card className="flex flex-col items-start justify-between">
            <div>
              <div className="text-sm text-gray-500">Preferences</div>
              <h3 className="text-xl font-semibold mt-2">Settings</h3>
              <p className="text-xs text-gray-400 mt-1">Manage your account</p>
            </div>
            <PrimaryButton onClick={onViewSettings} className="mt-4 bg-gray-700">
              Settings
            </PrimaryButton>
          </Card>
        </motion.div>
      </Card>

      {/* Tips Section */}
      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100 rounded-xl p-6">
        <h3 className="text-lg font-semibold text-blue-900 mb-3">💡 Interview Tips</h3>
        <ul className="space-y-2 text-sm text-blue-800">
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Use the STAR method (Situation, Task, Action, Result) for behavioral questions</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Speak clearly and maintain good posture — the webcam helps you practice this</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Take a moment to think before answering — it's better than rushing</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Review your feedback after each session to identify areas for improvement</span>
          </li>
        </ul>
      </div>
    </div>
  );
}

export default Dashboard;
