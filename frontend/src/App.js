// src/App.js
import React, { useState, useEffect } from 'react';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import InterviewSetup from './components/InterviewSetup';
import InterviewSession from './components/InterviewSession';
import Results from './components/Results';
import History from './components/History';
import Settings from './components/Settings';
import Header from './components/Header';
import DecorativeBG from './components/DecorativeBG';

function App() {
  const [user, setUser] = useState(null);
  const [currentView, setCurrentView] = useState('dashboard'); // dashboard, setup, interview, results, history, settings
  const [currentInterview, setCurrentInterview] = useState(null);

  useEffect(() => {
    // Check for saved user in localStorage
    const savedUser = localStorage.getItem('user');
    if (savedUser) {
      setUser(JSON.parse(savedUser));
    }
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
    localStorage.setItem('user', JSON.stringify(userData));
    setCurrentView('dashboard');
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
    setCurrentView('dashboard');
  };

  const handleStartInterview = () => {
    setCurrentView('setup');
  };

  const handleInterviewCreated = (interview) => {
    setCurrentInterview(interview);
    setCurrentView('interview');
  };

  const handleInterviewComplete = () => {
    setCurrentView('results');
  };

  const handleBackToDashboard = () => {
    setCurrentInterview(null);
    setCurrentView('dashboard');
  };

  // If not logged in, show Login screen
  if (!user) {
    return <Login onLogin={handleLogin} />;
  }

  return (
<div className="min-h-screen bg-gradient-to-br from-primary-200 via-primary-100 to-white">

      {/* Decorative background shapes */}
      <DecorativeBG />

      {/* App header */}
      <Header
        user={user}
        onSettings={() => setCurrentView('settings')}
        onHistory={() => setCurrentView('history')}
        onLogout={handleLogout}
      />

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {currentView === 'dashboard' && (
          <Dashboard
            user={user}
            onStartInterview={handleStartInterview}
            onViewHistory={() => setCurrentView('history')}
            onViewSettings={() => setCurrentView('settings')}
          />
        )}

        {currentView === 'setup' && (
          <InterviewSetup
            user={user}
            onInterviewCreated={handleInterviewCreated}
            onCancel={handleBackToDashboard}
          />
        )}

        {currentView === 'interview' && currentInterview && (
          <InterviewSession
            interview={currentInterview}
            onComplete={handleInterviewComplete}
            onCancel={handleBackToDashboard}
          />
        )}

        {currentView === 'results' && currentInterview && (
          <Results
            interviewId={currentInterview.id}
            onBackToDashboard={handleBackToDashboard}
          />
        )}

        {currentView === 'history' && (
          <History
            user={user}
            onBack={handleBackToDashboard}
            onViewInterview={(interview) => {
              setCurrentInterview(interview);
              setCurrentView('results');
            }}
          />
        )}

        {currentView === 'settings' && (
          <Settings
            user={user}
            onBack={handleBackToDashboard}
          />
        )}
      </main>
    </div>
  );
}

export default App;
