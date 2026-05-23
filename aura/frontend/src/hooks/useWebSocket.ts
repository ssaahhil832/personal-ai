import { useEffect, useRef, useCallback, useState } from "react";
import { getWsUrl } from "../services/api";

type MessageHandler = (data: any) => void;

export function useWebSocket(onMessage?: MessageHandler) {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const reconnectTimeoutRef = useRef<number>();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(getWsUrl());

      ws.onopen = () => {
        setConnected(true);
        console.log("AURA WebSocket connected");
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onMessage?.(data);
        } catch {
          onMessage?.({ type: "text", payload: { text: event.data } });
        }
      };

      ws.onclose = () => {
        setConnected(false);
        console.log("AURA WebSocket disconnected, reconnecting...");
        reconnectTimeoutRef.current = window.setTimeout(connect, 3000);
      };

      ws.onerror = () => {
        ws.close();
      };

      wsRef.current = ws;
    } catch (error) {
      console.error("WebSocket connection failed:", error);
      reconnectTimeoutRef.current = window.setTimeout(connect, 5000);
    }
  }, [onMessage]);

  const send = useCallback((data: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  const sendCommand = useCallback(
    (text: string) => {
      send({ type: "command", payload: { text } });
    },
    [send]
  );

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimeoutRef.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { connected, send, sendCommand };
}
