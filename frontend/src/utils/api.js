import axios from 'axios';

const API_BASE_URL = 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Auth endpoints
export const signup = async (email, password, name) => {
  const response = await api.post('/auth/signup', { email, password, name });
  return response.data;
};

export const login = async (email, password) => {
  const response = await api.post('/auth/login', { email, password });
  return response.data;
};

export const getUser = async (userId) => {
  const response = await api.get(`/auth/user/${userId}`);
  return response.data;
};

// Interview endpoints
export const createInterview = async (formData) => {
  const response = await api.post('/interview/create', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const getInterview = async (interviewId) => {
  const response = await api.get(`/interview/${interviewId}`);
  return response.data;
};

export const submitAnswer = async (interviewId, questionId, audioBlob) => {
  const formData = new FormData();
  formData.append('question_id', questionId);
  formData.append('audio', audioBlob, 'answer.webm');

  const response = await api.post(`/interview/${interviewId}/answer`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
      console.log(`Upload progress: ${percentCompleted}%`);
    },
  });
  return response.data;
};

export const completeInterview = async (interviewId) => {
  const response = await api.post(`/interview/${interviewId}/complete`);
  return response.data;
};

export const exportInterviewJSON = async (interviewId) => {
  const response = await api.get(`/interview/${interviewId}/export/json`, {
    responseType: 'blob',
  });
  return response.data;
};

export const exportInterviewPDF = async (interviewId) => {
  const response = await api.get(`/interview/${interviewId}/export/pdf`, {
    responseType: 'blob',
  });
  return response.data;
};

// History endpoints
export const getUserHistory = async (userId) => {
  const response = await api.get(`/history/user/${userId}`);
  return response.data;
};

export const getUserStats = async (userId) => {
  const response = await api.get(`/history/user/${userId}/stats`);
  return response.data;
};

export const deleteInterview = async (interviewId) => {
  const response = await api.delete(`/history/interview/${interviewId}/delete`);
  return response.data;
};

export default api;