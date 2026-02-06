import React, { useEffect, useState } from 'react';
import { FileText, Eye, Loader2 } from 'lucide-react';
import { getDocuments, getDocumentContent } from '../api';

const DocumentList = () => {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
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

  const handleView = async (filename) => {
    setSelectedDoc(filename);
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
    <div className="p-6 bg-white rounded-lg shadow-md border border-gray-200">
      <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
        <FileText className="w-5 h-5" /> Stored Documents
      </h2>
      <div className="flex gap-4">
        <div className="w-1/3 border-r pr-4 max-h-[500px] overflow-y-auto">
             {documents.length === 0 && <p className="text-gray-500 text-sm">No documents found.</p>}
             <ul className="space-y-2">
                {documents.map((doc) => (
                    <li key={doc} className="flex justify-between items-center p-2 hover:bg-gray-100 rounded text-sm">
                        <span className="truncate w-32" title={doc}>{doc}</span>
                        <button onClick={() => handleView(doc)} className="text-blue-600 hover:text-blue-800">
                            <Eye className="w-4 h-4" />
                        </button>
                    </li>
                ))}
             </ul>
        </div>
        <div className="w-2/3 pl-4 max-h-[500px] overflow-y-auto">
            {loading && <div className="flex justify-center p-4"><Loader2 className="animate-spin"/></div>}
            {selectedDoc && !loading && (
                <div>
                    <h3 className="font-bold mb-2 break-all text-sm">{selectedDoc}</h3>
                    <pre className="whitespace-pre-wrap text-xs text-gray-700 font-mono bg-gray-50 p-2 rounded border h-[400px] overflow-y-auto">{content}</pre>
                </div>
            )}
            {!selectedDoc && !loading && <p className="text-gray-400 text-sm">Select a document to view content.</p>}
        </div>
      </div>
      <button onClick={fetchDocs} className="mt-4 text-xs text-blue-500 hover:underline">Refresh List</button>
    </div>
  );
};
export default DocumentList;
