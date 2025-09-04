import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import "../styles.css";

const API_URL = "http://localhost:8000";

interface ProtectedProps {
  token: string;
  onLogout: () => void;
}

const Protected: React.FC<ProtectedProps> = ({ token, onLogout }) => {
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const verifyToken = async () => {
      try {
        const response = await axios.get(`${API_URL}/protected`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setMessage(response.data.message);
      } catch (err: unknown) {
        const axiosError = err as { response?: { status?: number } };
        if (axiosError.response?.status === 401) {
          onLogout();
          navigate("/login");
        } else {
          setError("An error occurred while accessing the protected route.");
        }
      } finally {
        setLoading(false);
      }
    };
    verifyToken();
  }, [token, onLogout, navigate]);

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  if (error) {
    return <div className="error">{error}</div>;
  }

  return (
    <div className="container">
      <h2 className="title">Protected Page</h2>
      <p>{message}</p>
      <button onClick={onLogout} className="button">
        Logout
      </button>
    </div>
  );
};

export default Protected;
