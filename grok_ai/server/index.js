import "dotenv/config";
import express from "express";
import cors from "cors";
import { GoogleGenerativeAI } from "@google/generative-ai";

const app = express();
const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(express.json());

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

app.post("/api/chat", async (req, res) => {
  try {
    const { message, history, model } = req.body;

    if (!message) {
      return res.status(400).json({ error: "Message is required" });
    }

    const modelInstance = genAI.getGenerativeModel({
      model: model || "gemini-2.0-flash",
    });

    let response;
    if (history && history.length > 0) {
      const chat = modelInstance.startChat({ history });
      const result = await chat.sendMessage(message);
      response = result.response.text();
    } else {
      const result = await modelInstance.generateContent(message);
      response = result.response.text();
    }

    res.json({ reply: response });
  } catch (error) {
    console.error("Gemini API Error:", error.message);
    res.status(500).json({ error: "Failed to get response" });
  }
});

app.post("/api/chat/stream", async (req, res) => {
  try {
    const { message, history, model } = req.body;

    if (!message) {
      res.write(`data: ${JSON.stringify({ error: "Message is required" })}\n\n`);
      return res.end();
    }

    const modelInstance = genAI.getGenerativeModel({
      model: model || "gemini-2.0-flash",
    });

    const chat = modelInstance.startChat({ history: history || [] });
    const result = await chat.sendMessageStream(message);

    res.setHeader("Content-Type", "text/event-stream");
    res.setHeader("Cache-Control", "no-cache");
    res.setHeader("Connection", "keep-alive");

    for await (const chunk of result.stream) {
      const chunkText = chunk.text();
      if (chunkText) {
        res.write(`data: ${JSON.stringify({ text: chunkText })}\n\n`);
      }
    }

    res.write(`data: ${JSON.stringify({ done: true })}\n\n`);
    res.end();
  } catch (error) {
    console.error("Stream Error:", error.message);
    res.write(`data: ${JSON.stringify({ error: error.message })}\n\n`);
    res.end();
  }
});

app.get("/api/health", (req, res) => {
  res.json({ status: "ok" });
});

app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
