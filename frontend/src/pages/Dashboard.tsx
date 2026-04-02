import { useBrokerWebSocket } from "../hooks/useBrokerWebSocket";
import { useAuth } from "../context/AuthContext";
import { useNavigate } from "react-router-dom";

export default function Dashboard() {
  const { messages, sendMessage } = useBrokerWebSocket("shoonya", "u123");
  const { logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login"); // redirect after logout
  };

  const subscribeNifty = () => {
    sendMessage({ action: "subscribe", broker: "shoonya", symbol: "NIFTY" });
  };

  const placeOrder = () => {
    sendMessage({
      action: "order",
      broker: "shoonya",
      user_id: "u123",
      order: {
        symbol: "NIFTY",
        side: "BUY",
        qty: 10,
        order_type: "LIMIT",
        price: 22500.5,
        product: "MIS",
        validity: "DAY",
      },
    });
  };

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <button
          onClick={handleLogout}
          className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600"
        >
          Logout
        </button>
        
        <button
          onClick={logout}
          className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600"
        >
          Logout
        </button>
      </div>

      <div className="space-x-2">
        <button
          onClick={subscribeNifty}
          className="bg-green-600 text-white px-4 py-2 rounded"
        >
          Subscribe NIFTY
        </button>
        <button
          onClick={placeOrder}
          className="bg-blue-600 text-white px-4 py-2 rounded"
        >
          Place Order
        </button>
      </div>

      <div className="mt-6">
        <h2 className="font-semibold">Messages:</h2>
        <pre className="bg-gray-100 p-2 rounded overflow-x-auto">
          {JSON.stringify(messages, null, 2)}
        </pre>
      </div>
    </div>
  );
}
