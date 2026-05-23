import { useEffect, useRef, useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatMessage from "../components/ChatMessage";
import ChatInput from "../components/ChatInput";
import WelcomeScreen from "../components/WelcomeScreen";
import TypingIndicator from "../components/TypingIndicator";
import FloatingParticles from "../components/FloatingParticles";
import { useChat } from "../hooks/useChat";
import { useSpeech } from "../hooks/useSpeech";
import { motion, AnimatePresence } from "framer-motion";

const ChatPage = () => {
  const {
    conversations,
    activeId,
    messages,
    isLoading,
    error,
    selectedModel,
    streamingText,
    sendMessage,
    createNewChat,
    switchChat,
    deleteChat,
    clearAllChats,
    regenerate,
    exportChat,
    changeModel,
    setError,
  } = useChat();

  const {
    isListening,
    isSpeaking,
    startListening,
    stopListening,
    speak,
    stopSpeaking,
  } = useSpeech();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingText]);

  const handleSend = (content) => {
    sendMessage(content);
  };

  const handleSuggestionClick = (text) => {
    sendMessage(text);
  };

  const handleSpeak = (text) => {
    if (isSpeaking) {
      stopSpeaking();
    } else {
      speak(text);
    }
  };

  const handleVoiceResult = (transcript) => {
    if (transcript.trim()) {
      handleSend(transcript);
    }
  };

  const handleStartListening = () => {
    startListening(handleVoiceResult, (err) => {
      console.error("Speech error:", err);
    });
  };

  const displayedMessages = streamingText
    ? [
        ...messages,
        { id: "streaming", role: "model", content: streamingText },
      ]
    : messages;

  const hasMessages = messages.length > 0;

  return (
    <div className="h-screen flex overflow-hidden bg-dark-950">
      <FloatingParticles />

      <Sidebar
        conversations={conversations}
        activeId={activeId}
        onNewChat={() => {
          createNewChat();
          setSidebarOpen(false);
        }}
        onSwitchChat={switchChat}
        onDeleteChat={deleteChat}
        onClearAll={clearAllChats}
        onExport={exportChat}
        selectedModel={selectedModel}
        onChangeModel={changeModel}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex-1 flex flex-col relative z-10 min-w-0">
        <header className="glass border-b border-white/5 px-4 py-2.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="md:hidden p-1.5 rounded-lg hover:bg-white/5 text-gray-400"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 6.75h16.5M3.75 12h16.5m-16.5 5.25h16.5" />
              </svg>
            </button>
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-accent-500 to-purple-600 flex items-center justify-center md:hidden">
                <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
                </svg>
              </div>
              <h1 className="text-sm font-medium text-white">
                {activeId ? "Chat" : "Grok AI"}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {hasMessages && (
              <>
                <button
                  onClick={regenerate}
                  disabled={isLoading || messages.length < 2}
                  className="px-3 py-1.5 rounded-lg glass glass-hover text-xs text-gray-300 hover:text-white transition-all disabled:opacity-30 disabled:cursor-not-allowed flex items-center gap-1.5"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
                  </svg>
                  Regenerate
                </button>
                <button
                  onClick={exportChat}
                  className="p-1.5 rounded-lg glass glass-hover text-gray-400 hover:text-white transition-all"
                  title="Export chat"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
                  </svg>
                </button>
              </>
            )}
          </div>
        </header>

        <div
          ref={messagesContainerRef}
          className="flex-1 overflow-y-auto"
        >
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mx-4 mt-4 p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm flex items-center gap-2"
            >
              <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
              </svg>
              <span className="flex-1">{error}</span>
              <button
                onClick={() => setError(null)}
                className="p-1 rounded hover:bg-white/5"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </motion.div>
          )}

          {!hasMessages && !streamingText ? (
            <WelcomeScreen onSuggestionClick={handleSuggestionClick} />
          ) : (
            <div className="max-w-4xl mx-auto py-4">
              <AnimatePresence>
                {displayedMessages.map((msg, index) => (
                  <ChatMessage
                    key={msg.id || index}
                    message={msg}
                    isStreaming={msg.id === "streaming"}
                    onSpeak={handleSpeak}
                    isSpeaking={
                      isSpeaking && msg.content === messages[messages.length - 1]?.content
                    }
                  />
                ))}
              </AnimatePresence>

              {isLoading && !streamingText && <TypingIndicator />}

              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        <ChatInput
          onSend={handleSend}
          isLoading={isLoading}
          isListening={isListening}
          onStartListening={handleStartListening}
          onStopListening={stopListening}
        />
      </div>
    </div>
  );
};

export default ChatPage;
