import { useState, useCallback, useEffect, useRef } from "react";
import axios from "axios";
import {
  loadConversations,
  saveConversations,
  loadActiveConversation,
  saveActiveConversation,
  loadSelectedModel,
  saveSelectedModel,
  generateId,
} from "../utils/storage";

const API_BASE = "/api";

export const useChat = () => {
  const [conversations, setConversations] = useState(loadConversations);
  const [activeId, setActiveId] = useState(loadActiveConversation);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedModel, setSelectedModel] = useState(loadSelectedModel);
  const [streamingText, setStreamingText] = useState("");
  const abortControllerRef = useRef(null);

  const activeConversation = conversations.find((c) => c.id === activeId);

  useEffect(() => {
    if (activeConversation) {
      setMessages(activeConversation.messages);
    } else {
      setMessages([]);
    }
  }, [activeId]);

  useEffect(() => {
    saveConversations(conversations);
  }, [conversations]);

  useEffect(() => {
    saveActiveConversation(activeId);
  }, [activeId]);

  useEffect(() => {
    saveSelectedModel(selectedModel);
  }, [selectedModel]);

  const updateConversation = useCallback((convId, updates) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === convId ? { ...c, ...updates } : c))
    );
  }, []);

  const createNewChat = useCallback(() => {
    const id = generateId();
    const newConv = {
      id,
      title: "New Chat",
      messages: [],
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      model: selectedModel,
    };
    setConversations((prev) => [newConv, ...prev]);
    setActiveId(id);
    setMessages([]);
    setError(null);
    return id;
  }, [selectedModel]);

  const switchChat = useCallback((id) => {
    setActiveId(id);
    setError(null);
    setStreamingText("");
  }, []);

  const deleteChat = useCallback((id) => {
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (activeId === id) {
      const remaining = conversations.filter((c) => c.id !== id);
      if (remaining.length > 0) {
        setActiveId(remaining[0].id);
      } else {
        setActiveId(null);
        setMessages([]);
      }
    }
  }, [activeId, conversations]);

  const clearAllChats = useCallback(() => {
    setConversations([]);
    setActiveId(null);
    setMessages([]);
    setError(null);
  }, []);

  const sendMessage = useCallback(
    async (content) => {
      if (!content.trim() || isLoading) return;

      let convId = activeId;
      if (!convId) {
        convId = createNewChat();
      }

      const userMessage = {
        id: generateId(),
        role: "user",
        content: content.trim(),
        timestamp: new Date().toISOString(),
      };

      const updatedMessages = [...messages, userMessage];
      setMessages(updatedMessages);
      setIsLoading(true);
      setError(null);
      setStreamingText("");

      const history = updatedMessages.map((m) => ({
        role: m.role === "user" ? "user" : "model",
        parts: [{ text: m.content }],
      }));

      updateConversation(convId, {
        messages: updatedMessages,
        updatedAt: new Date().toISOString(),
        title:
          updatedMessages.filter((m) => m.role === "user").length === 1
            ? content.trim().substring(0, 50)
            : undefined,
      });

      try {
        abortControllerRef.current = new AbortController();

        const response = await axios.post(
          `${API_BASE}/chat/stream`,
          {
            message: content.trim(),
            history: history.slice(0, -1),
            model: selectedModel,
          },
          {
            signal: abortControllerRef.current.signal,
            responseType: "text",
            headers: { Accept: "text/event-stream" },
            adapter: "fetch",
          }
        );

        const lines = response.data.split("\n");
        let fullResponse = "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const data = JSON.parse(line.slice(6));
              if (data.error) {
                throw new Error(data.error);
              }
              if (data.done) break;
              if (data.text) {
                fullResponse += data.text;
                setStreamingText(fullResponse);
              }
            } catch (e) {
              if (e.message !== "done" && !e.message.includes("data:")) {
                throw e;
              }
            }
          }
        }

        const aiMessage = {
          id: generateId(),
          role: "model",
          content: fullResponse,
          timestamp: new Date().toISOString(),
        };

        const finalMessages = [...updatedMessages, aiMessage];
        setMessages(finalMessages);
        setStreamingText("");

        updateConversation(convId, {
          messages: finalMessages,
          updatedAt: new Date().toISOString(),
        });
      } catch (err) {
        if (err.name === "CanceledError" || err.name === "AbortError") return;

        const fallbackResponse = await axios
          .post(`${API_BASE}/chat`, {
            message: content.trim(),
            history: history.slice(0, -1),
            model: selectedModel,
          })
          .catch(() => null);

        if (fallbackResponse?.data?.reply) {
          const aiMessage = {
            id: generateId(),
            role: "model",
            content: fallbackResponse.data.reply,
            timestamp: new Date().toISOString(),
          };

          const finalMessages = [...updatedMessages, aiMessage];
          setMessages(finalMessages);

          updateConversation(convId, {
            messages: finalMessages,
            updatedAt: new Date().toISOString(),
          });
        } else {
          const apiError = err.response?.data?.error || err.message || "";
          let userMessage = "Failed to get response. Check your API key.";
          if (apiError.includes("429") || apiError.includes("quota")) {
            userMessage = "API quota exceeded. Wait a minute and retry, or get a new free key at https://aistudio.google.com/app/apikey";
          }
          setError(userMessage);
          updateConversation(convId, {
            messages: updatedMessages,
            updatedAt: new Date().toISOString(),
          });
        }
      } finally {
        setIsLoading(false);
        setStreamingText("");
        abortControllerRef.current = null;
      }
    },
    [activeId, isLoading, messages, selectedModel, createNewChat, updateConversation]
  );

  const regenerate = useCallback(async () => {
    if (messages.length < 2) return;

    const lastUserMessage = [...messages]
      .reverse()
      .find((m) => m.role === "user");
    if (!lastUserMessage) return;

    const messagesWithoutLastAI = messages.filter(
      (m) => m.id !== messages[messages.length - 1].id
    );

    setMessages(messagesWithoutLastAI);
    updateConversation(activeId, { messages: messagesWithoutLastAI });

    await sendMessage(lastUserMessage.content);
  }, [messages, activeId, updateConversation, sendMessage]);

  const exportChat = useCallback(() => {
    if (messages.length === 0) return;

    const markdown = messages
      .map((m) => {
        const role = m.role === "user" ? "**You**" : "**AI**";
        return `${role}:\n${m.content}\n`;
      })
      .join("\n---\n\n");

    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `grok-chat-${Date.now()}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }, [messages]);

  const changeModel = useCallback((model) => {
    setSelectedModel(model);
  }, []);

  return {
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
  };
};
