import { useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:5001/api";

function App() {
  const [registerForm, setRegisterForm] = useState({
    company_name: "",
    email: "",
    password: "",
  });

  const [loginForm, setLoginForm] = useState({
    email: "",
    password: "",
  });

  const [loggedInUser, setLoggedInUser] = useState(null);
  const [storageData, setStorageData] = useState(null);
  const [topupAmount, setTopupAmount] = useState("");
  const [usageAmount, setUsageAmount] = useState("");
  const [refillAmount, setRefillAmount] = useState("");
  const [message, setMessage] = useState("");

  async function registerUser(e) {
    e.preventDefault();
    setMessage("");

    try {
      const response = await fetch(`${API_BASE}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(registerForm),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Registration failed");
        return;
      }

      setMessage("Registration successful. You can now log in.");
      setRegisterForm({ company_name: "", email: "", password: "" });
    } catch {
      setMessage("Server error during registration");
    }
  }

  async function loginUser(e) {
    e.preventDefault();
    setMessage("");

    try {
      const response = await fetch(`${API_BASE}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(loginForm),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Login failed");
        return;
      }

      setLoggedInUser(data.user);
      setMessage(`Welcome, ${data.user.company_name}`);
      loadStorage(data.user.company_name);
    } catch {
      setMessage("Server error during login");
    }
  }

  async function loadStorage(companyName) {
    try {
      const response = await fetch(
        `${API_BASE}/storage/${encodeURIComponent(companyName)}`
      );
      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Failed to load storage");
        return;
      }

      setStorageData(data);
    } catch {
      setMessage("Server error loading storage");
    }
  }

  async function topUpBalance(e) {
    e.preventDefault();
    setMessage("");

    if (!loggedInUser) return;

    try {
      const response = await fetch(`${API_BASE}/topup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: loggedInUser.id,
          amount: topupAmount,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Top-up failed");
        return;
      }

      setLoggedInUser({ ...loggedInUser, balance: data.balance });
      setTopupAmount("");
      setMessage("Top-up successful");
    } catch {
      setMessage("Server error during top-up");
    }
  }

  async function useWater(e) {
    e.preventDefault();
    setMessage("");

    if (!loggedInUser) return;

    try {
      const response = await fetch(`${API_BASE}/use-water`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: loggedInUser.company_name,
          liters_used: usageAmount,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Failed to use water");
        return;
      }

      setStorageData({
        ...storageData,
        current_level: data.current_level,
        capacity: data.capacity,
        percentage: data.percentage,
      });
      setUsageAmount("");
      setMessage("Water usage recorded");
    } catch {
      setMessage("Server error recording water use");
    }
  }

  async function refillStorage(e) {
    e.preventDefault();
    setMessage("");

    if (!loggedInUser) return;

    try {
      const response = await fetch(`${API_BASE}/refill`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: loggedInUser.company_name,
          refill_amount: refillAmount,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Failed to refill storage");
        return;
      }

      setStorageData({
        ...storageData,
        current_level: data.current_level,
        capacity: data.capacity,
        percentage: data.percentage,
      });
      setRefillAmount("");
      setMessage("Storage refilled");
    } catch {
      setMessage("Server error during refill");
    }
  }

  function logout() {
    setLoggedInUser(null);
    setStorageData(null);
    setLoginForm({ email: "", password: "" });
    setMessage("Logged out");
  }

  return (
    <div className="container">
      <h1>Water Delivery Teaching App</h1>
      <p className="subtitle">React + Flask API demo</p>

      {message && <div className="message">{message}</div>}

      {!loggedInUser && (
        <div className="grid">
          <div className="card">
            <h2>Register</h2>
            <form onSubmit={registerUser}>
              <input
                type="text"
                placeholder="Company name"
                value={registerForm.company_name}
                onChange={(e) =>
                  setRegisterForm({
                    ...registerForm,
                    company_name: e.target.value,
                  })
                }
              />
              <input
                type="email"
                placeholder="Email"
                value={registerForm.email}
                onChange={(e) =>
                  setRegisterForm({ ...registerForm, email: e.target.value })
                }
              />
              <input
                type="password"
                placeholder="Password"
                value={registerForm.password}
                onChange={(e) =>
                  setRegisterForm({ ...registerForm, password: e.target.value })
                }
              />
              <button type="submit">Register</button>
            </form>
          </div>

          <div className="card">
            <h2>Login</h2>
            <form onSubmit={loginUser}>
              <input
                type="email"
                placeholder="Email"
                value={loginForm.email}
                onChange={(e) =>
                  setLoginForm({ ...loginForm, email: e.target.value })
                }
              />
              <input
                type="password"
                placeholder="Password"
                value={loginForm.password}
                onChange={(e) =>
                  setLoginForm({ ...loginForm, password: e.target.value })
                }
              />
              <button type="submit">Login</button>
            </form>
          </div>
        </div>
      )}

      {loggedInUser && (
        <div className="dashboard">
          <div className="card">
            <h2>Account</h2>
            <p><strong>Company:</strong> {loggedInUser.company_name}</p>
            <p><strong>Email:</strong> {loggedInUser.email}</p>
            <p><strong>Balance:</strong> £{Number(loggedInUser.balance).toFixed(2)}</p>
            <button onClick={logout}>Logout</button>
          </div>

          <div className="card">
            <h2>Top Up Balance</h2>
            <form onSubmit={topUpBalance}>
              <input
                type="number"
                step="0.01"
                placeholder="Enter amount"
                value={topupAmount}
                onChange={(e) => setTopupAmount(e.target.value)}
              />
              <button type="submit">Top Up</button>
            </form>
          </div>

          {storageData && (
            <div className="card">
              <h2>Water Storage Monitor</h2>
              <p><strong>Current Level:</strong> {storageData.current_level} L</p>
              <p><strong>Capacity:</strong> {storageData.capacity} L</p>
              <p><strong>Filled:</strong> {storageData.percentage}%</p>
              <p><strong>Last Updated:</strong> {storageData.last_updated}</p>

              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${storageData.percentage}%` }}
                ></div>
              </div>
            </div>
          )}

          <div className="card">
            <h2>Simulate Water Use</h2>
            <form onSubmit={useWater}>
              <input
                type="number"
                placeholder="Liters used"
                value={usageAmount}
                onChange={(e) => setUsageAmount(e.target.value)}
              />
              <button type="submit">Use Water</button>
            </form>
          </div>

          <div className="card">
            <h2>Refill Storage</h2>
            <form onSubmit={refillStorage}>
              <input
                type="number"
                placeholder="Refill liters"
                value={refillAmount}
                onChange={(e) => setRefillAmount(e.target.value)}
              />
              <button type="submit">Refill</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;