import { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import "../styles.css";

const API_URL = "http://localhost:8000";

interface RegisterProps {
  onSuccess: (token: string) => void; // Updated to accept token
}

const Register: React.FC<RegisterProps> = ({ onSuccess }) => {
  const [username, setUsername] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await axios.post(`${API_URL}/register`, {
        username,
        password,
      }, {
        headers: { "Content-Type": "application/json" }
      });
      if (response.data.message === "User registered successfully") {
        setSuccess("Registration successful! Redirecting to login...");
        // Simulate login flow (in reality, redirect to login and let user log in)
        setTimeout(() => navigate("/login"), 2000);
      }
    } catch (err: unknown) {
      const axiosError = err as { response?: { status?: number; data?: { detail?: string } } };
      setError(axiosError.response?.data?.detail || 
        (axiosError.response?.status === 405 ? "Method not allowed. Use form submission." : "Registration failed."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h2 className="title">Register</h2>
      {loading && <div className="spinner">Registering...</div>}
      {error && <p className="error">{error}</p>}
      {success && <p className="success">{success}</p>}
      <form onSubmit={handleSubmit}>
        <input
          type="text"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          placeholder="Username"
          required
          className="input"
        />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password"
          required
          className="input"
        />
        <button type="submit" disabled={loading} className="button">
          {loading ? "Registering..." : "Register"}
        </button>
      </form>
    </div>
  );
};

export default Register;