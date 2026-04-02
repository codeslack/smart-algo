import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../utils/axios";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleLogin = async () => {
    try {
      // Create form data instead of a JSON object
      const formData = new URLSearchParams();
      formData.append("username", username);
      formData.append("password", password);

      const resp = await api.post("/login", formData, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" }
      });

      login(resp.data.access_token);
      navigate("/dashboard");
    } catch (err) {
      console.error(err);
      alert("Invalid credentials or Server Error");
    }
  };


  return (
    <div className="flex flex-col items-center justify-center h-screen bg-gray-50">
      <form onSubmit={(e) => { e.preventDefault(); handleLogin(); }} className="flex flex-col items-center justify-center h-screen bg-gray-50">
        <h2 className="text-2xl font-semibold mb-4">Login</h2>
        <input
          type="text"
          placeholder="Username"
          className="border p-2 mb-2 w-64"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
        <input
          type="password"
          placeholder="Password"
          className="border p-2 mb-4 w-64"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <button
          onClick={handleLogin}
          className="bg-blue-600 text-white px-4 py-2 rounded"
        >
          Login
        </button>
      </form>
    </div>
  );
}
