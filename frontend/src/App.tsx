import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  Link,
} from "react-router-dom"; // Added Link for navigation
import { useState } from "react";
import Login from "./components/login";
import Register from "./components/register";
import Protected from "./components/protected";

function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem("token"));

  const handleLogin = (newToken: string) => {
    localStorage.setItem("token", newToken);
    setToken(newToken);
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    setToken(null);
  };

  // Optional: Add navigation links to prevent direct URL GET
  return (
    <Router>
      <div>
        {token && <button onClick={handleLogout}>Logout</button>}
        <nav>
          <Link to="/login">Login</Link> | 
          <Link to="/register">Register</Link>
        </nav>
        <Routes>
          <Route
            path="/register"
            element={<Register onSuccess={handleLogin} />} // Aligns with token expectation
          />
          <Route path="/login" element={<Login onLogin={handleLogin} />} />
          <Route
            path="/protected"
            element={
              token ? (
                <Protected token={token} onLogout={handleLogout} />
              ) : (
                <Navigate to="/login" />
              )
            }
          />
          <Route path="*" element={<Navigate to="/login" />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;