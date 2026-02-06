import axios from 'axios';

const API_URL = 'http://localhost:8000';

export const uploadFile = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await axios.post(`${API_URL}/upload`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const searchDocuments = async (query) => {
  const response = await axios.get(`${API_URL}/search`, {
    params: { q: query },
  });
  return response.data;
};

export const getDocuments = async () => {
  const response = await axios.get(`${API_URL}/documents`);
  return response.data;
};

export const getDocumentContent = async (filename) => {
  const response = await axios.get(`${API_URL}/documents/${filename}`);
  return response.data;
};

export const sendChat = async (message, selectedFiles, history) => {
  const response = await axios.post(`${API_URL}/chat`, {
    message,
    selected_files: selectedFiles,
    history
  });
  return response.data;
};
