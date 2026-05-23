import { Router } from "express";
import { sendMessage, getModels } from "../controllers/chatController.js";

const router = Router();

router.post("/", sendMessage);
router.get("/models", getModels);

export default router;
