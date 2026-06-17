"use client";

import { useEffect, useRef, useState } from "react";

const WS_URL =
  typeof window !== "undefined"
    ? (process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws")
    : "ws://localhost:8000/ws";

export type WsStatus = "connecting" | "open" | "closed" | "error";

export interface WsMessage {
  type?: string;
  [key: string]: unknown;
}

export interface UseWebSocketResult {
  status: WsStatus;
  lastMessage: WsMessage | null;
  lastMessageAt: string | null;
}

export function useWebSocket(): UseWebSocketResult {
  const [status, setStatus] = useState<WsStatus>("connecting");
  const [lastMessage, setLastMessage] = useState<WsMessage | null>(null);
  const [lastMessageAt, setLastMessageAt] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let active = true;

    function connect() {
      if (!active) return;
      setStatus("connecting");
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => active && setStatus("open");

      ws.onmessage = (ev) => {
        if (!active) return;
        try {
          const msg = JSON.parse(ev.data as string) as WsMessage;
          setLastMessage(msg);
          setLastMessageAt(new Date().toLocaleTimeString());
        } catch {
          // Non-JSON frame – ignore
        }
      };

      ws.onerror = () => active && setStatus("error");

      ws.onclose = () => {
        if (!active) return;
        setStatus("closed");
        // Attempt reconnect after 5 s
        reconnectTimer.current = setTimeout(connect, 5000);
      };
    }

    connect();

    return () => {
      active = false;
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, []);

  return { status, lastMessage, lastMessageAt };
}
