import React, { useState, useRef, useEffect } from 'react';
import { submitAnswer, completeInterview } from '../utils/api';

export default function InterviewSession({ interview, onComplete, onCancel }) {
  // Keep a local copy so we don't mutate props directly
  const [localInterview, setLocalInterview] = useState(() => ({ ...(interview || {}) }));
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [stream, setStream] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState('');

  const videoRef = useRef(null);
  const timerRef = useRef(null);
  const audioRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);

  // Defensive helpers
  useEffect(() => {
    setLocalInterview({ ...(interview || {}) });
    setCurrentQuestionIndex(0);
  }, [interview]);

  const questions = Array.isArray(localInterview?.questions) ? localInterview.questions : [];
  const currentQuestion =
    questions.length > 0 && currentQuestionIndex < questions.length
      ? questions[currentQuestionIndex]
      : null;

  const progress = questions.length > 0 ? ((currentQuestionIndex + 1) / questions.length) * 100 : 0;

  // Start webcam on mount
  useEffect(() => {
    startWebcam();

    // warn on close if recording or uploading
    const beforeUnload = (e) => {
      if (isRecording || uploading) {
        e.preventDefault();
        e.returnValue = '';
      }
    };
    window.addEventListener('beforeunload', beforeUnload);

    return () => {
      stopWebcam();
      window.removeEventListener('beforeunload', beforeUnload);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const startWebcam = async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      setStream(mediaStream);
      if (videoRef.current) videoRef.current.srcObject = mediaStream;
      setError('');
    } catch (err) {
      console.error('Error accessing devices:', err);
      if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
        setError('Camera or microphone permission denied. Please allow access and reload the page.');
      } else if (err?.name === 'NotFoundError' || err?.name === 'OverconstrainedError') {
        setError('No camera or microphone found. Please connect a device and try again.');
      } else {
        setError('Unable to access camera/microphone. Please check your browser settings.');
      }
    }
  };

  const stopWebcam = () => {
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      setStream(null);
    }
  };

  // Recording (audio-only)
  const startRecording = () => {
    if (!stream) {
      setError('Camera/microphone not available');
      return;
    }
    setError('');
    audioChunksRef.current = [];

    try {
      const audioStream = new MediaStream(stream.getAudioTracks());
      const audioOptions = { mimeType: 'audio/webm;codecs=opus' };
      let audioRecorder;
      try {
        audioRecorder = new MediaRecorder(audioStream, audioOptions);
      } catch (err) {
        audioRecorder = new MediaRecorder(audioStream);
      }

      audioRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) audioChunksRef.current.push(e.data);
      };

      audioRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        await handleAudioRecordingComplete(audioBlob);
      };

      audioRecorder.start();
      audioRecorderRef.current = audioRecorder;

      setIsRecording(true);
      setRecordingTime(0);
      timerRef.current = setInterval(() => setRecordingTime((s) => s + 1), 1000);
    } catch (err) {
      console.error('Error starting audio recording:', err);
      setError('Failed to start recording');
    }
  };

  const stopRecording = () => {
    if (audioRecorderRef.current && isRecording) {
      try {
        audioRecorderRef.current.stop();
      } catch (err) {
        console.warn('Error stopping audio recorder', err);
      }
      setIsRecording(false);
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }
  };

  // Upload & move to next
  const handleAudioRecordingComplete = async (audioBlob) => {
    if (!currentQuestion) {
      setError('No active question to submit for.');
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    setError('');

    try {
      // submitAnswer expects a blob; we can track progress client-side if backend supports chunked uploads.
      // We'll use a simple approach: call the API and show indeterminate spinner + small progress animation.
      const response = await submitAnswer(localInterview.id || interview.id, currentQuestion.id, audioBlob);

      // Update local interview safely
      if (response?.question) {
        setLocalInterview((prev) => {
          const copy = { ...(prev || {}) };
          copy.questions = Array.isArray(copy.questions) ? [...copy.questions] : [];
          copy.questions[currentQuestionIndex] = response.question;
          return copy;
        });
      }

      // move on
      if (currentQuestionIndex < questions.length - 1) {
        setCurrentQuestionIndex((i) => i + 1);
      } else {
        // finalize
        await completeInterview(localInterview.id || interview.id);
        stopWebcam();
        onComplete();
      }
    } catch (err) {
      console.error('Error submitting answer:', err);
      setError('Failed to submit answer. Please try again.');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const handleSkip = async () => {
    if (isRecording || uploading) return;
    if (currentQuestionIndex < questions.length - 1) {
      setCurrentQuestionIndex((i) => i + 1);
    } else {
      await completeInterview(localInterview.id || interview.id);
      stopWebcam();
      onComplete();
    }
  };

  return (
    <div className="max-w-6xl mx-auto">
      {/* Top: progress & basic info */}
      <div className="mb-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="text-sm text-gray-600">Question {currentQuestionIndex + 1} of {questions.length || 0}</div>
          <div className="text-xl font-semibold text-gray-900 mt-1">
            {currentQuestion?.question_text ?? 'No question available'}
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-sm text-gray-500">{progress.toFixed(0)}% Complete</div>
          <div className="w-48 bg-gray-200 rounded-full h-2 overflow-hidden">
            <div
              className="h-2 bg-primary-600 transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="mb-6 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: webcam / controls */}
        <div className="space-y-4">
          <div className="bg-white rounded-xl shadow-soft overflow-hidden">
            <div className="relative bg-gray-900" style={{ paddingBottom: '65%' }}>
              <video
                ref={videoRef}
                autoPlay
                muted
                playsInline
                className="absolute inset-0 w-full h-full object-cover"
              />
              {isRecording && (
                <div className="absolute top-4 left-4 flex items-center gap-2 bg-black/60 text-white px-3 py-1 rounded-full">
                  <span className="animate-pulse text-red-400">●</span>
                  <span className="text-sm font-medium">REC • {formatTime(recordingTime)}</span>
                </div>
              )}
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-soft p-6">
            {/* Primary control */}
            <div className="mb-4">
              {!isRecording && !uploading && (
                <button
                  onClick={startRecording}
                  className="w-full inline-flex items-center justify-center gap-3 py-4 rounded-xl bg-primary-600 text-white text-lg font-medium shadow-md hover:bg-primary-700 transition-transform transform hover:-translate-y-0.5"
                  aria-label="Start recording answer"
                >
                  <svg className="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <rect x="9" y="2" width="6" height="11" rx="3" stroke="white" strokeWidth="1.5" />
                    <path d="M19 11a7 7 0 01-14 0" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
                  </svg>
                  Start Recording Answer
                </button>
              )}

              {isRecording && (
                <button
                  onClick={stopRecording}
                  className="w-full inline-flex items-center justify-center gap-3 py-4 rounded-xl bg-gray-800 text-white text-lg font-medium shadow-md hover:bg-black transition-transform transform hover:-translate-y-0.5"
                  aria-label="Stop recording answer"
                >
                  <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                    <rect x="7" y="7" width="10" height="10" rx="2" />
                  </svg>
                  Stop Recording
                </button>
              )}

              {uploading && (
                <div className="w-full flex items-center justify-center gap-3 py-4">
                  <svg className="animate-spin w-6 h-6 text-primary-600" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="2" opacity="0.2" />
                    <path d="M22 12a10 10 0 00-10-10" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  </svg>
                  <div className="text-sm text-gray-600">Processing your answer…</div>
                </div>
              )}
            </div>

            {/* Secondary controls */}
            <div className="flex gap-3">
              <button
                onClick={handleSkip}
                disabled={isRecording || uploading}
                className="flex-1 py-2 rounded-lg border border-gray-200 text-gray-700 hover:bg-gray-50 disabled:opacity-50"
              >
                Skip Question
              </button>
              <button
                onClick={() => {
                  if (isRecording || uploading) return;
                  if (window.confirm('End interview? Your current progress will be saved.')) {
                    stopWebcam();
                    onCancel();
                  }
                }}
                disabled={isRecording || uploading}
                className="flex-1 py-2 rounded-lg border border-red-200 text-red-700 hover:bg-red-50 disabled:opacity-50"
              >
                End Interview
              </button>
            </div>

            {/* Small status */}
            <div className="mt-4 text-xs text-gray-500 flex justify-between">
              <div>Mic: {stream ? 'Connected' : 'Not connected'}</div>
              <div>{isRecording ? `${formatTime(recordingTime)}` : uploading ? 'Uploading…' : 'Ready'}</div>
            </div>
          </div>
        </div>

        {/* Right: question + tips + details */}
        <div className="space-y-4">
          <div className="bg-white rounded-xl shadow-soft p-6">
            <div className="mb-3">
              <span className="inline-block px-3 py-1 bg-primary-100 text-primary-700 rounded-full text-sm font-medium">
                {localInterview?.interview_type ?? interview?.interview_type}
              </span>
            </div>

            <h2 className="text-2xl font-bold text-gray-900 mb-4">
              {currentQuestion?.question_text ?? 'No question to display'}
            </h2>

            <div className="bg-blue-50 border border-blue-100 rounded-lg p-4">
              <h3 className="font-semibold text-blue-900 mb-2">💡 Tips for answering</h3>
              <ul className="text-sm text-blue-800 space-y-1">
                <li>• Take a moment to gather your thoughts</li>
                <li>• Speak clearly and at a steady pace</li>
                <li>• Provide specific examples when possible</li>
                <li>• Aim for 1–2 minutes per answer</li>
              </ul>
            </div>

            {/* If question has previous user answer or ideal answer, show short preview */}
            {currentQuestion && (currentQuestion.user_answer || currentQuestion.ideal_answer) && (
              <div className="mt-4 grid grid-cols-1 gap-3">
                {currentQuestion.user_answer && (
                  <div className="bg-gray-50 p-3 rounded-md text-sm text-gray-700">
                    <div className="text-xs text-gray-500 mb-1">Your last answer</div>
                    <div>{currentQuestion.user_answer}</div>
                  </div>
                )}
                {currentQuestion.ideal_answer && (
                  <div className="bg-green-50 p-3 rounded-md text-sm text-gray-700">
                    <div className="text-xs text-green-700 mb-1 font-medium">Ideal answer</div>
                    <div>{currentQuestion.ideal_answer}</div>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="bg-white rounded-xl shadow-soft p-6">
            <h3 className="font-semibold text-gray-900 mb-3">Interview Details</h3>
            <div className="space-y-2 text-sm text-gray-700">
              <div className="flex justify-between">
                <div className="text-gray-500">Role</div>
                <div className="font-medium">{localInterview?.job_role ?? interview?.job_role ?? '—'}</div>
              </div>
              <div className="flex justify-between">
                <div className="text-gray-500">Type</div>
                <div className="font-medium">{localInterview?.interview_type ?? interview?.interview_type ?? '—'}</div>
              </div>
              <div className="flex justify-between">
                <div className="text-gray-500">Questions</div>
                <div className="font-medium">{questions.length}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
