import React, { useState } from 'react';
import { Upload as UploadIcon, Loader2, FileText, CheckCircle, AlertCircle } from 'lucide-react';
import { uploadFile } from '../api';

const Upload = ({ onUploadSuccess }) => {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState(null); // 'success', 'error'
  const [message, setMessage] = useState('');

  const handleFileChange = (e) => {
    if (e.target.files[0]) {
      setFile(e.target.files[0]);
      setStatus(null);
      setMessage('');
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setStatus(null);
    try {
      const result = await uploadFile(file);
      setStatus('success');
      setMessage(`Processed ${result.filename} with ${result.chunks_count} chunks.`);
      setFile(null);
      // Reset file input
      const fileInput = document.querySelector('input[type="file"]');
      if (fileInput) fileInput.value = '';

      if (onUploadSuccess) onUploadSuccess();
    } catch (error) {
      console.error(error);
      setStatus('error');
      setMessage(error.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="p-6 bg-white rounded-lg shadow-md border border-gray-200">
      <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
        <UploadIcon className="w-5 h-5" /> Upload Document
      </h2>

      <div className="flex flex-col gap-4">
        <input
          type="file"
          onChange={handleFileChange}
          accept=".pdf,.docx,.txt"
          className="block w-full text-sm text-gray-500
            file:mr-4 file:py-2 file:px-4
            file:rounded-full file:border-0
            file:text-sm file:font-semibold
            file:bg-blue-50 file:text-blue-700
            hover:file:bg-blue-100"
        />

        {file && (
            <div className="flex items-center gap-2 text-sm text-gray-700">
                <FileText className="w-4 h-4"/> {file.name}
            </div>
        )}

        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className={`px-4 py-2 rounded-md text-white font-medium flex items-center justify-center gap-2
            ${!file || uploading ? 'bg-gray-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}`}
        >
          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Upload & Process'}
        </button>

        {status === 'success' && (
          <div className="p-3 bg-green-50 text-green-700 rounded-md text-sm flex items-center gap-2">
            <CheckCircle className="w-4 h-4" /> {message}
          </div>
        )}

        {status === 'error' && (
          <div className="p-3 bg-red-50 text-red-700 rounded-md text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4" /> {message}
          </div>
        )}
      </div>
    </div>
  );
};

export default Upload;
