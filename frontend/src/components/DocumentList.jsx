import React, { useEffect, useState } from 'react';
import { FileText, Eye, Loader2, CheckSquare, Square } from 'lucide-react';
import { getDocuments, getDocumentContent } from '../api';

const DocumentList = ({ onSelectionChange }) => {
  const [documents, setDocuments] = useState([]);
  const [selectedDocs, setSelectedDocs] = useState([]); // Array of filenames
  const [viewingDoc, setViewingDoc] = useState(null);
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchDocs();
  }, []);

  const fetchDocs = async () => {
    try {
      const data = await getDocuments();
      setDocuments(data.documents);
    } catch (e) {
      console.error(e);
    }
  };

  const toggleSelect = (doc) => {
    const newSelection = selectedDocs.includes(doc)
      ? selectedDocs.filter(d => d !== doc)
      : [...selectedDocs, doc];

    setSelectedDocs(newSelection);
    onSelectionChange(newSelection);
  };

  const handleView = async (filename) => {
    setViewingDoc(filename);
    setLoading(true);
    try {
      const data = await getDocumentContent(filename);
      setContent(data.content);
    } catch (e) {
      console.error(e);
      setContent('Error loading content');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-lg shadow-md border border-gray-200">
      <div className="p-4 border-b">
        <h2 className="text-lg font-bold flex items-center gap-2">
          <FileText className="w-5 h-5" /> Workspace
        </h2>
        <button onClick={fetchDocs} className="text-xs text-blue-500 hover:underline mt-1">Refresh List</button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
         {documents.length === 0 && <p className="text-gray-500 text-sm p-2">No documents found.</p>}
         <ul className="space-y-1">
            {documents.map((doc) => {
                const isSelected = selectedDocs.includes(doc);
                return (
                <li key={doc} className={`flex justify-between items-center p-2 rounded text-sm group ${isSelected ? 'bg-blue-50' : 'hover:bg-gray-50'}`}>
                    <div className="flex items-center gap-2 flex-1 min-w-0 cursor-pointer" onClick={() => toggleSelect(doc)}>
                        {isSelected ? <CheckSquare className="w-4 h-4 text-blue-600 flex-shrink-0" /> : <Square className="w-4 h-4 text-gray-400 flex-shrink-0" />}
                        <span className="truncate w-full" title={doc}>{doc}</span>
                    </div>
                    <button onClick={(e) => { e.stopPropagation(); handleView(doc); }} className="text-gray-400 hover:text-blue-600 p-1">
                        <Eye className="w-4 h-4" />
                    </button>
                </li>
            )})}
         </ul>
      </div>

      {viewingDoc && (
        <div className="border-t p-2 bg-gray-50 max-h-[200px] overflow-y-auto">
             <div className="flex justify-between items-center mb-1">
                <span className="font-bold text-xs truncate">{viewingDoc}</span>
                <button onClick={() => setViewingDoc(null)} className="text-xs text-gray-500">Close</button>
             </div>
             {loading ? <Loader2 className="w-4 h-4 animate-spin"/> : (
                 <pre className="whitespace-pre-wrap text-[10px] text-gray-700 font-mono">{content.slice(0, 1000) + (content.length > 1000 ? "..." : "")}</pre>
             )}
        </div>
      )}
    </div>
  );
};
export default DocumentList;
