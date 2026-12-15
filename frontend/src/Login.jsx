import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "./api";
import "./Auth.css";
import { useAuth } from "./AuthContext";

function Login() {
  const navigate = useNavigate();
  const { setUser } = useAuth();

  const [form, setForm] = useState({
    email: "",
    password: ""
  });

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
     await apiRequest("/api/login", {
  method: "POST",
  body: JSON.stringify(form)
});

const data = await apiRequest("/api/me");
setUser(data.user);

navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };
const handleDemoLogin = async () => {
  setError("");

  const email = import.meta.env.VITE_DEMO_EMAIL;
  const password = import.meta.env.VITE_DEMO_PASSWORD;

  if (!email || !password) {
    setError("Demo credentials are not configured.");
    return;
  }

  setDemoLoading(true);

  try {
    await apiRequest("/api/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });

    const data = await apiRequest("/api/me");
    setUser(data.user);
    navigate("/dashboard");
  } catch (err) {
    setError(err.message);
  } finally {
    setDemoLoading(false);
  }
};
  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>Welcome Back</h1>
        <p>Login to your BriefReady account</p>

        <form onSubmit={handleSubmit}>
          <label>Email Address</label>
          <input
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            placeholder="Enter your email"
            required
          />

          <label>Password</label>
          <input
            type="password"
            name="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Enter your password"
            required
          />

          {error && <div className="auth-error">{error}</div>}

          <button type="submit" disabled={loading}>
            {loading ? "Logging in..." : "Login"}
          </button>
        </form>
<div className="demo-section">
  <div className="demo-divider">
    <span>OR</span>
  </div>

  <h3>Explore BriefReady Demo</h3>
  <p>Want to explore without creating an account?</p>

  <div className="demo-credentials">
    <p>
      <strong>Email:</strong>{" "}
      {import.meta.env.VITE_DEMO_EMAIL}
    </p>
    <p>
      <strong>Password:</strong>{" "}
      {import.meta.env.VITE_DEMO_PASSWORD}
    </p>
  </div>

  <button
    type="button"
    onClick={handleDemoLogin}
    disabled={demoLoading || loading}
    className="demo-login-btn"
  >
    {demoLoading ? "Logging in..." : "Login as Demo"}
  </button>
</div>
        <div className="auth-footer">
          Don't have an account? <Link to="/signup">Sign Up</Link>
        </div>
      </div>
    </div>
  );
}

export default Login;