import React, { useState } from 'react';
import Upload from './components/Upload';
import DocumentList from './components/DocumentList';
import Chat from './components/Chat';
import { Database } from 'lucide-react';

function App() {
  const [selectedFiles, setSelectedFiles] = useState([]);

  // Callback from DocumentList
  const handleSelectionChange = (files) => {
    setSelectedFiles(files);
  };

  return (
    <div className="h-screen bg-gray-100 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="bg-white border-b px-6 py-4 flex items-center gap-3 shadow-sm z-10 flex-shrink-0">
          <div className="p-2 bg-blue-600 rounded-lg text-white">
            <Database className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">LangGraph RAG Agent</h1>
            <p className="text-xs text-gray-500">Gemini 1.5 • ChromaDB • LangGraph</p>
          </div>
        </header>

        {/* Main Layout */}
        <div className="flex-1 flex overflow-hidden">
            {/* Sidebar: Upload & Workspace */}
            <div className="w-80 bg-gray-50 border-r flex flex-col p-4 gap-4 overflow-hidden">
                <Upload onUploadSuccess={() => {
                    // Trigger refresh in DocumentList if possible, or we rely on user clicking refresh
                    // Better: Pass a trigger prop or use context. For now, simple.
                }} />
                <div className="flex-1 overflow-hidden flex flex-col">
                    <DocumentList onSelectionChange={handleSelectionChange} />
                </div>
            </div>

            {/* Main Content: Chat */}
            <div className="flex-1 p-4 overflow-hidden">
                <Chat selectedFiles={selectedFiles} />
            </div>
        </div>
    </div>
  );
}

export default App;
