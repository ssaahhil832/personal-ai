import { getModel } from "../config/gemini.js";

export const sendMessage = async (req, res) => {
  try {
    const { message, history, model } = req.body;

    if (!message) {
      return res.status(400).json({ error: "Message is required" });
    }

    const modelInstance = getModel(model);
    const chat = modelInstance.startChat({ history: history || [] });
    const result = await chat.sendMessage(message);
    const text = result.response.text();

    res.json({ reply: text });
  } catch (error) {
    console.error("Gemini API Error:", error.message);
    res.status(500).json({ error: "Failed to get response" });
  }
};

export const getModels = async (req, res) => {
  try {
    const { MODELS } = await import("../config/gemini.js");
    res.json({ models: Object.keys(MODELS) });
  } catch (error) {
    res.status(500).json({ error: "Failed to get models" });
  }
};
