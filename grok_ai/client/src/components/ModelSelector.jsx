import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

const models = [
  { id: "gemini-2.0-flash", name: "Gemini 2.0 Flash", desc: "Fast & efficient" },
  { id: "gemini-2.0-flash-lite", name: "Gemini 2.0 Flash Lite", desc: "Lightweight" },
  { id: "gemini-1.5-pro", name: "Gemini 1.5 Pro", desc: "Most capable" },
  { id: "gemini-1.5-flash", name: "Gemini 1.5 Flash", desc: "Balanced" },
];

const ModelSelector = ({ selected, onChange }) => {
  const [isOpen, setIsOpen] = useState(false);

  const current = models.find((m) => m.id === selected) || models[0];

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-1.5 rounded-lg glass glass-hover text-xs text-gray-300 hover:text-white transition-all"
      >
        <svg
          className="w-3.5 h-3.5 text-accent-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M10.5 6h9.75M10.5 6a1.5 1.5 0 11-3 0m3 0a1.5 1.5 0 10-3 0M3.75 6H7.5m3 12h9.75m-9.75 0a1.5 1.5 0 01-3 0m3 0a1.5 1.5 0 00-3 0m-3.75 0H7.5m9-6h3.75m-3.75 0a1.5 1.5 0 01-3 0m3 0a1.5 1.5 0 00-3 0m-9.75 0h9.75"
          />
        </svg>
        <span className="hidden sm:inline">{current.name}</span>
        <span className="sm:hidden">{current.name.split(" ").slice(0, 2).join(" ")}</span>
        <svg
          className={`w-3 h-3 transition-transform ${isOpen ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" />
        </svg>
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -5, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -5, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute top-full mt-2 right-0 w-56 glass rounded-xl border border-white/10 shadow-2xl shadow-black/50 overflow-hidden z-50"
          >
            {models.map((model) => (
              <button
                key={model.id}
                onClick={() => {
                  onChange(model.id);
                  setIsOpen(false);
                }}
                className={`w-full px-4 py-2.5 text-left transition-all hover:bg-white/5 ${
                  selected === model.id ? "bg-accent-500/10 border-l-2 border-accent-500" : ""
                }`}
              >
                <div className="text-sm font-medium text-white">{model.name}</div>
                <div className="text-xs text-gray-400 mt-0.5">{model.desc}</div>
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default ModelSelector;
