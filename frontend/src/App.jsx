import React from 'react';
import Upload from './components/Upload';
import Search from './components/Search';
import DocumentList from './components/DocumentList';
import { Database } from 'lucide-react';

function App() {
  return (
    <div className="min-h-screen bg-gray-100 p-8">
      <div className="max-w-6xl mx-auto space-y-8">
        <header className="flex items-center gap-3 mb-8">
          <div className="p-2 bg-blue-600 rounded-lg text-white">
            <Database className="w-8 h-8" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">LangGraph RAG Demo</h1>
            <p className="text-gray-500">Local GPU Embeddings & Vector Search</p>
          </div>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
          <Upload />
          <Search />
        </div>

        <div className="w-full">
            <DocumentList />
        </div>
      </div>
    </div>
  );
}

export default App;
