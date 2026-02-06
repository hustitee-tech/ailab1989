import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Loader2, Sparkles, FileText, MessageSquare } from 'lucide-react';
import { sendChat } from '../api';

const Chat = ({ selectedFiles }) => {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! Select documents from the workspace to start chatting.' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      // Pass history excluding the latest user message we just added locally for optimistic UI
      // Actually backend expects full history including the new one usually?
      // Our API takes { message, history }. We send previous history.
      const history = messages.filter(m => m.role !== 'system'); // Filter system if any

      const data = await sendChat(userMessage.content, selectedFiles, history);

      const assistantMessage = {
        role: 'assistant',
        content: data.response,
        intent: data.intent
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
        console.error(error);
      setMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-lg shadow-md border border-gray-200 overflow-hidden">
      <div className="p-4 border-b bg-gray-50 flex justify-between items-center">
        <h2 className="text-lg font-bold flex items-center gap-2">
          <Bot className="w-5 h-5" /> AI Chat
        </h2>
        <div className="text-xs text-gray-500">
            {selectedFiles.length > 0 ? (
                <span className="flex items-center gap-1 text-blue-600 font-medium">
                    <FileText className="w-3 h-3" /> {selectedFiles.length} files context
                </span>
            ) : (
                <span>General Chat</span>
            )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] rounded-lg p-3 ${
              msg.role === 'user'
                ? 'bg-blue-600 text-white rounded-br-none'
                : 'bg-gray-100 text-gray-800 rounded-bl-none'
            }`}>
              <div className="flex items-center gap-2 mb-1 opacity-75 text-xs">
                 {msg.role === 'user' ? <User className="w-3 h-3" /> : <Bot className="w-3 h-3" />}
                 <span>{msg.role === 'user' ? 'You' : 'Gemini'}</span>
                 {msg.intent && <span className="bg-gray-200 text-gray-600 px-1 rounded text-[10px] uppercase">{msg.intent}</span>}
              </div>
              <p className="whitespace-pre-wrap text-sm">{msg.content}</p>
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-lg p-3 rounded-bl-none flex items-center gap-2">
               <Loader2 className="w-4 h-4 animate-spin text-gray-500" />
               <span className="text-xs text-gray-500">Thinking...</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSend} className="p-4 border-t flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={selectedFiles.length > 0 ? "Ask about selected files..." : "Type a message..."}
          className="flex-1 px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-400 flex items-center justify-center"
        >
          {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
        </button>
      </form>
    </div>
  );
};

export default Chat;
