import React, { useState } from 'react';
import { Search as SearchIcon, Loader2 } from 'lucide-react';
import { searchDocuments } from '../api';

const Search = () => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setSearched(true);
    try {
      const data = await searchDocuments(query);
      setResults(data);
    } catch (error) {
      console.error('Search failed', error);
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 bg-white rounded-lg shadow-md border border-gray-200 h-full">
      <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
        <SearchIcon className="w-5 h-5" /> RAG Search
      </h2>

      <form onSubmit={handleSearch} className="flex gap-2 mb-6">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question or search keywords..."
          className="flex-1 px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 disabled:bg-gray-400"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Search'}
        </button>
      </form>

      <div className="space-y-4">
        {searched && results.length === 0 && !loading && (
          <p className="text-gray-500 text-center">No results found.</p>
        )}

        {results.map((result, index) => (
          <div key={index} className="p-4 bg-gray-50 rounded-md border border-gray-100">
            <p className="text-gray-800 text-sm mb-2">{result.content}</p>
            <div className="flex justify-between items-center text-xs text-gray-500">
                <span>Source: {result.source}</span>
                <span>Score: {result.score?.toFixed(4)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default Search;
