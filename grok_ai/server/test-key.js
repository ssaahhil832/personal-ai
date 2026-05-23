import { GoogleGenerativeAI } from "@google/generative-ai";
import dotenv from "dotenv";

dotenv.config();

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

async function test() {
  const model = genAI.getGenerativeModel({
    model: "gemini-2.0-flash",
  });

  const result = await model.generateContent("Say hello in one word");
  console.log("API Response:", result.response.text());
  console.log("API key is working!");
}

test().catch((err) => {
  console.error("API Error:", err.message);
  if (err.message.includes("429")) {
    console.log("Quota exceeded. Get a new key at https://aistudio.google.com/app/apikey");
  }
});
