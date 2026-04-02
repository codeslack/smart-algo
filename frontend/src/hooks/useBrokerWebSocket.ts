import { useEffect, useRef, useState } from "react";

type OrderData = Record<string, string | number | boolean>;

interface WsMessage {
  action: string;
  broker?: string;
  symbol?: string;
  order?: OrderData;
  user_id?: string;
}


/*
// useBrokerWebSocket.ts

// Dynamic URL generation
const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const host = window.location.host; // This will be 'smart-algo.test'
const WS_URL = `${protocol}//${host}/ws?broker=shoonya&user_id=u123`;

// ... inside your hook
const socket = new WebSocket(WS_URL);

*/

export function useBrokerWebSocket(broker: string, userId: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const [messages, setMessages] = useState<WsMessage[]>([]);

  useEffect(() => {
    // // Replace localhost:8000 with your proxy domain
    // const wsUrl = `wss://smart-algo.test/ws?broker=shoonya&user_id=u123`;

    const ws = new WebSocket(
      `ws://localhost:8000/ws?broker=${broker}&user_id=${userId}`,
    );
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages((prev) => [...prev, data]);
    };

    ws.onclose = () => {
      console.log("WebSocket closed");
    };

    return () => {
      ws.close();
    };
  }, [broker, userId]);

  const sendMessage = (message: WsMessage) => {
    if (wsRef.current && wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current?.send(JSON.stringify(message));
    } else {
      console.warn("WebSocket is not open. Queuing or dropping message.");
    }
  };

  return { messages, sendMessage };
}
