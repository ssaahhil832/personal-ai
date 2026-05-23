const STORAGE_KEYS = {
  CONVERSATIONS: "grok_conversations",
  ACTIVE_CONVERSATION: "grok_active_conversation",
  THEME: "grok_theme",
  MODEL: "grok_model",
};

export const loadConversations = () => {
  try {
    const data = localStorage.getItem(STORAGE_KEYS.CONVERSATIONS);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
};

export const saveConversations = (conversations) => {
  try {
    localStorage.setItem(
      STORAGE_KEYS.CONVERSATIONS,
      JSON.stringify(conversations)
    );
  } catch (e) {
    console.error("Failed to save conversations:", e);
  }
};

export const loadActiveConversation = () => {
  try {
    return localStorage.getItem(STORAGE_KEYS.ACTIVE_CONVERSATION) || null;
  } catch {
    return null;
  }
};

export const saveActiveConversation = (id) => {
  try {
    if (id) {
      localStorage.setItem(STORAGE_KEYS.ACTIVE_CONVERSATION, id);
    } else {
      localStorage.removeItem(STORAGE_KEYS.ACTIVE_CONVERSATION);
    }
  } catch (e) {
    console.error("Failed to save active conversation:", e);
  }
};

export const loadSelectedModel = () => {
  try {
    return localStorage.getItem(STORAGE_KEYS.MODEL) || "gemini-2.0-flash";
  } catch {
    return "gemini-2.0-flash";
  }
};

export const saveSelectedModel = (model) => {
  try {
    localStorage.setItem(STORAGE_KEYS.MODEL, model);
  } catch (e) {
    console.error("Failed to save model:", e);
  }
};

export const generateId = () => {
  return Date.now().toString(36) + Math.random().toString(36).substring(2);
};

export const formatTimestamp = (date) => {
  const d = new Date(date);
  const now = new Date();
  const diff = now - d;
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));

  if (days === 0) {
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } else if (days === 1) {
    return "Yesterday";
  } else if (days < 7) {
    return d.toLocaleDateString([], { weekday: "short" });
  }
  return d.toLocaleDateString([], { month: "short", day: "numeric" });
};

export const truncateText = (text, max = 40) => {
  if (text.length <= max) return text;
  return text.substring(0, max) + "...";
};
