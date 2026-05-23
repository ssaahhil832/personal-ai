import { useState, useEffect, useRef } from "react";
import { api } from "./services/api";

// ── WebM → WAV conversion ──────────────────────────────────────
function audioBufferToWavBlob(buffer: AudioBuffer): Blob {
  const numChannels = buffer.numberOfChannels
  const sampleRate = buffer.sampleRate
  const data = buffer.getChannelData(0)
  const bytesPerSample = 2
  const dataLength = data.length * bytesPerSample
  const headerLength = 44
  const totalLength = headerLength + dataLength
  const ab = new ArrayBuffer(totalLength)
  const v = new DataView(ab)

  const w = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) v.setUint8(off + i, s.charCodeAt(i))
  }

  w(0, "RIFF"); v.setUint32(4, totalLength - 8, true); w(8, "WAVE")
  w(12, "fmt "); v.setUint32(16, 16, true)
  v.setUint16(20, 1, true); v.setUint16(22, numChannels, true)
  v.setUint32(24, sampleRate, true)
  v.setUint32(28, sampleRate * numChannels * bytesPerSample, true)
  v.setUint16(32, numChannels * bytesPerSample, true); v.setUint16(34, 16, true)
  w(36, "data"); v.setUint32(40, dataLength, true)

  let off = 44
  for (let i = 0; i < data.length; i++) {
    const s = Math.max(-1, Math.min(1, data[i]))
    v.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true)
    off += 2
  }

  return new Blob([ab], { type: "audio/wav" })
}

async function webmToWav(webm: Blob): Promise<Blob> {
  const ctx = new AudioContext()
  const ab = await webm.arrayBuffer()
  const buf = await ctx.decodeAudioData(ab)
  return audioBufferToWavBlob(buf)
}

type Status = "idle" | "listening" | "thinking" | "speaking";

interface Msg {
  id: string;
  text: string;
  from: "user" | "aura";
  status?: string;
}

export default function App() {
  const [messages, setMessages] = useState<Msg[]>([
    { id: "0", text: "Hi, I'm AURA. How can I help?", from: "aura" },
  ]);
  const [status, setStatus] = useState<Status>("idle");
  const [connected, setConnected] = useState(false);
  const [backendOk, setBackendOk] = useState(false);
  const [textInput, setTextInput] = useState("");
  const [pendingCmdId, setPendingCmdId] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const transcriptRef = useRef("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Check backend + WebSocket on mount
  useEffect(() => {
    async function init() {
      try {
        const s = await api.status();
        setBackendOk(true);
        setConnected(true);
      } catch { setConnected(false); }
      try {
        const cmds = await api.getRecentCommands(5);
        if (cmds.length > 0) {
          const userMsgs = cmds.map((c: any) => ({
            id: c.id,
            text: c.text,
            from: "user" as const,
            status: c.status,
          }));
          const auraMsgs = cmds
            .filter((c: any) => c.result)
            .map((c: any) => ({
              id: c.id + "-r",
              text: c.result || "Done",
              from: "aura" as const,
            }));
          setMessages((prev) => [...prev, ...userMsgs, ...auraMsgs].slice(-20));
        }
      } catch {}
    }
    init();
  }, []);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const addMsg = (m: Msg) => setMessages((p) => [...p, m].slice(-30));

  const processCommand = async (text: string) => {
    addMsg({ id: Date.now().toString(), text, from: "user" });
    setStatus("thinking");
    try {
      const result = await api.sendCommand(text, true);
      if (result.status === "awaiting_confirmation") {
        setPendingCmdId(result.id);
        addMsg({ id: result.id + "-r", text: `⚠️ ${result.confirmation_message || "Confirm this action?"}`, from: "aura", status: result.status });
        setStatus("idle");
        return;
      }
      const reply = result.result || `OK: ${result.intent || "done"}`;
      addMsg({ id: result.id + "-r", text: reply, from: "aura", status: result.status });
      try { await api.speakText(reply); } catch {}
      setStatus("idle");
    } catch (err: any) {
      addMsg({ id: "e" + Date.now(), text: "Error: " + (err.message || "something failed"), from: "aura", status: "error" });
      setStatus("idle");
    }
  };

  const handleConfirm = async () => {
    if (!pendingCmdId) return;
    setStatus("thinking");
    try {
      const result = await api.confirmCommand(pendingCmdId);
      const reply = result.result || "Done";
      addMsg({ id: pendingCmdId + "-r", text: reply, from: "aura", status: result.status });
      try { await api.speakText(reply); } catch {}
    } catch (err: any) {
      addMsg({ id: "e" + Date.now(), text: "Error: " + (err.message || "confirmation failed"), from: "aura", status: "error" });
    }
    setPendingCmdId(null);
    setStatus("idle");
  };

  const handleCancel = async () => {
    if (!pendingCmdId) return;
    try { await api.cancelCommand(pendingCmdId); } catch {}
    addMsg({ id: pendingCmdId + "-c", text: "Cancelled", from: "aura", status: "cancelled" });
    setPendingCmdId(null);
  };

  const handleVoiceToggle = async () => {
    if (status === "listening") {
      mediaRecorderRef.current?.stop();
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream, { mimeType: "audio/webm" });
      mediaRecorderRef.current = mr;
      audioChunksRef.current = [];

      mr.ondataavailable = (e) => { if (e.data.size > 0) audioChunksRef.current.push(e.data); };

      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const webmBlob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        if (webmBlob.size < 2000) { setStatus("idle"); return; }

        setStatus("thinking");
        try {
          const wavBlob = await webmToWav(webmBlob);
          const result = await api.transcribeAudio(wavBlob);
          const text = result?.text?.trim();
          if (text && text.length > 1) {
            transcriptRef.current = text;
            await processCommand(text);
          } else {
            addMsg({ id: "e" + Date.now(), text: "Could not understand audio. Try speaking clearly.", from: "aura", status: "error" });
            setStatus("idle");
          }
        } catch {
          addMsg({ id: "e" + Date.now(), text: "Audio transcription failed. Try typing your command.", from: "aura", status: "error" });
          setStatus("idle");
        }
      };

      mr.start();
      setStatus("listening");
      setTimeout(() => { if (mr.state === "recording") mr.stop(); }, 7000);
    } catch {
      setStatus("idle");
    }
  };

  // Wake word hotkey
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.altKey && e.code === "Space") {
        e.preventDefault();
        handleVoiceToggle();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [status]);

  return (
    <div className="h-screen flex flex-col glass glow-ring relative overflow-hidden">
      {/* Top - Avatar + Status */}
      <div className="flex flex-col items-center pt-6 pb-4 shrink-0">
        {connected && backendOk ? (
          <span className="status-dot connected absolute top-3 right-3" />
        ) : (
          <span className="status-dot disconnected absolute top-3 right-3" />
        )}
        <button onClick={() => { (window as any).electronAPI?.hide(); }} className="absolute top-3 left-3 text-[var(--aura-muted)] hover:text-white text-xs no-drag">✕</button>

        {/* AI Avatar */}
        <div className="avatar-container">
          <div className="avatar-face">
            <div className={`avatar-eye left ${status === "listening" ? "listening" : ""} ${status === "speaking" ? "speaking" : ""}`} />
            <div className={`avatar-eye right ${status === "listening" ? "listening" : ""} ${status === "speaking" ? "speaking" : ""}`} />
            <div className="avatar-mouth">
              {[1,2,3,4,5].map((i) => (
                <div key={i} className="bar" style={{
                  height: status === "speaking" ? `${6 + Math.random() * 8}px` : "3px",
                  opacity: status === "speaking" ? 1 : 0.3,
                  background: status === "speaking" ? "#50c878" : "var(--aura-primary)",
                }} />
              ))}
            </div>
          </div>
        </div>

        {/* Status label */}
        <span className="text-xs mt-2 font-medium" style={{
          color: status === "listening" ? "#ff4444" : status === "thinking" ? "#ffb432" : status === "speaking" ? "#50c878" : "var(--aura-muted)",
        }}>
          {status === "idle" && "Tap mic or press Alt+Space"}
          {status === "listening" && "Listening..."}
          {status === "thinking" && "Thinking..."}
          {status === "speaking" && "Speaking..."}
        </span>

        {/* Waveform */}
        {(status === "listening" || status === "speaking") && (
          <div className="waveform mt-2">
            {Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="bar" />
            ))}
          </div>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-3 space-y-2">
        {messages.map((m) => (
          <div key={m.id} className={`animate-fade-in flex ${m.from === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[85%] px-3 py-2 rounded-2xl text-sm ${
              m.from === "user"
                ? "bg-[var(--aura-primary)]/15 text-white rounded-tr-sm"
                : "bg-[var(--aura-surface)] text-[var(--aura-text)] rounded-tl-sm border border-[var(--aura-border)]/30"
            }`}>
              {m.text}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Bottom - Input & Mic */}
      <div className="shrink-0 flex flex-col gap-2 pb-5 pt-2 px-3">
        {pendingCmdId ? (
          <div className="flex items-center justify-center gap-3">
            <button onClick={handleConfirm} className="px-4 py-2 rounded-lg bg-green-600/80 text-white text-sm hover:bg-green-500">Confirm</button>
            <button onClick={handleCancel} className="px-4 py-2 rounded-lg bg-red-600/40 text-[var(--aura-muted)] text-sm hover:bg-red-500/60">Cancel</button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <input
              ref={inputRef}
              type="text"
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && textInput.trim() && status !== "thinking") {
                  processCommand(textInput.trim());
                  setTextInput("");
                }
              }}
              placeholder="Type a command..."
              className="flex-1 bg-[var(--aura-surface)]/60 border border-[var(--aura-border)]/40 rounded-xl px-3 py-2 text-sm text-white placeholder-[var(--aura-muted)] outline-none focus:border-[var(--aura-primary)]/50"
              disabled={status === "thinking"}
            />
            <button
              onClick={() => {
                if (textInput.trim() && status !== "thinking") {
                  processCommand(textInput.trim());
                  setTextInput("");
                }
              }}
              className="px-3 py-2 rounded-xl bg-[var(--aura-primary)]/20 text-[var(--aura-primary)] hover:bg-[var(--aura-primary)]/30 disabled:opacity-30"
              disabled={status === "thinking" || !textInput.trim()}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
              </svg>
            </button>
            <button
              onClick={handleVoiceToggle}
              className={`mic-btn ${status === "listening" ? "listening" : status === "thinking" ? "processing" : "idle"}`}
              disabled={status === "thinking"}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            </button>
          </div>
        )}
        <div className="flex items-center justify-center gap-2">
          <span className="text-[10px] text-[var(--aura-muted)]">
            {connected ? "● Online" : "○ Offline"}
          </span>
          {status === "listening" && <span className="text-[10px] text-red-400">● Recording…</span>}
        </div>
      </div>
    </div>
  );
}

declare global {
  interface Window { electronAPI?: { hide: () => void }; }
}
