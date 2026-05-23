import { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";

const ChatInput = ({
  onSend,
  isLoading,
  isListening,
  onStartListening,
  onStopListening,
}) => {
  const [input, setInput] = useState("");
  const textareaRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height =
        Math.min(textareaRef.current.scrollHeight, 200) + "px";
    }
  }, [input]);

  const handleSubmit = () => {
    if (input.trim() && !isLoading) {
      onSend(input);
      setInput("");
      if (textareaRef.current) {
        textareaRef.current.style.height = "auto";
      }
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="border-t border-white/5 bg-dark-950/80 backdrop-blur-xl"
    >
      <div className="max-w-4xl mx-auto px-4 py-3">
        <div className="relative flex items-end gap-2 glass rounded-2xl p-2 border border-white/5 focus-within:border-accent-500/30 transition-all">
          <button
            onClick={isListening ? onStopListening : onStartListening}
            className={`p-2 rounded-xl transition-all flex-shrink-0 ${
              isListening
                ? "bg-red-500/20 text-red-400 animate-pulse"
                : "text-gray-400 hover:text-white hover:bg-white/5"
            }`}
            title={isListening ? "Stop recording" : "Voice input"}
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 18.75a6 6 0 006-6v-1.5m-6 7.5a6 6 0 01-6-6v-1.5m6 7.5v3.75m-3.75 0h7.5M12 15.75a3 3 0 01-3-3V4.5a3 3 0 116 0v8.25a3 3 0 01-3 3z" />
            </svg>
          </button>

          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Message Grok AI..."
            rows={1}
            className="flex-1 bg-transparent text-white placeholder-gray-400 resize-none max-h-[200px] py-2 px-1 text-sm outline-none"
            disabled={isLoading}
          />

          <button
            onClick={handleSubmit}
            disabled={!input.trim() || isLoading}
            className={`p-2 rounded-xl transition-all flex-shrink-0 ${
              input.trim() && !isLoading
                ? "bg-accent-600 text-white hover:bg-accent-500 shadow-lg shadow-accent-500/20"
                : "text-gray-500 cursor-not-allowed"
            }`}
          >
            {isLoading ? (
              <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            ) : (
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
              </svg>
            )}
          </button>
        </div>

        <p className="text-[10px] text-gray-500 text-center mt-2">
          Grok AI can make mistakes. Verify important information.
        </p>
      </div>
    </motion.div>
  );
};

export default ChatInput;
