import { GoogleGenerativeAI } from "@google/generative-ai";

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

const MODELS = {
  "gemini-2.0-flash": "gemini-2.0-flash",
  "gemini-2.0-flash-lite": "gemini-2.0-flash-lite",
  "gemini-1.5-pro": "gemini-1.5-pro",
  "gemini-1.5-flash": "gemini-1.5-flash",
};

const getModel = (modelName = "gemini-2.0-flash") => {
  const name = MODELS[modelName] || MODELS["gemini-2.0-flash"];
  return genAI.getGenerativeModel({ model: name });
};

export { genAI, getModel, MODELS };
