
import { useState } from "react";
import "./App.css";

const navigation = [
  { label: "Overview", icon: "▦" },
  { label: "Catalog Explorer", icon: "⌕" },
  { label: "Data Quality", icon: "◈" },
  { label: "AI Assistant", icon: "✦" },
  { label: "API Analytics", icon: "⌁" },
];

const metrics = [
  {
    title: "Total Products",
    value: "4,574",
    change: "Across 2 catalogs",
    icon: "▦",
    color: "blue",
  },
  {
    title: "Pricing Issues",
    value: "438",
    change: "Requires review",
    icon: "₹",
    color: "orange",
  },
  {
    title: "Expired Options",
    value: "186",
    change: "56 marked price-bearing",
    icon: "◷",
    color: "red",
  },
  {
    title: "Data Quality",
    value: "92.4%",
    change: "Catalog health score",
    icon: "✓",
    color: "green",
  },
];

const qualityItems = [
  {
    name: "Expired options marked price-bearing",
    description: "Options past validity date with has_price = Yes",
    count: 56,
    severity: "High",
  },
  {
    name: "Missing pricing information",
    description: "Products with incomplete price records",
    count: 110,
    severity: "High",
  },
  {
    name: "Zero-margin records",
    description: "Cost and list price are equal",
    count: 76,
    severity: "Critical",
  },
  {
    name: "Missing currency",
    description: "Available prices without currency information",
    count: 177,
    severity: "Medium",
  },
];

const activity = [
  {
    name: "Pricing validation",
    category: "Data Quality",
    records: "438 records",
    status: "Completed",
    time: "Recently",
  },
  {
    name: "Expired option audit",
    category: "Validity Check",
    records: "186 records",
    status: "Completed",
    time: "Recently",
  },
  {
    name: "Third-party parts audit",
    category: "Catalog Analysis",
    records: "29 records",
    status: "Completed",
    time: "Recently",
  },
];

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [search, setSearch] = useState("");

  const filteredActivity = activity.filter((item) =>
    item.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">P</div>
          <div>
            <h2>Philips</h2>
            <span>Catalog Intelligence</span>
          </div>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => (
            <button
              key={item.label}
              className={`nav-item ${
                activePage === item.label ? "active" : ""
              }`}
              onClick={() => setActivePage(item.label)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="agent-card">
            <div className="agent-status">
              <span className="status-dot" />
              Agent Online
            </div>
            <p>Groq-powered catalog assistant</p>
          </div>

          <div className="profile">
            <div className="profile-avatar">AI</div>
            <div>
              <strong>Catalog Admin</strong>
              <span>Administrator</span>
            </div>
            <span className="profile-menu">⋯</span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-separator">/</span>
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-actions">
            <div className="system-status">
              <span className="status-dot" />
              System operational
            </div>
            <button className="notification-button" title="Notifications">
              ♧
              <span className="notification-badge" />
            </button>
          </div>
        </header>

        <section className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">INTELLIGENCE CENTER</div>
              <h1>{activePage}</h1>
              <p>
                Monitor your product catalog, pricing integrity, and AI insights.
              </p>
            </div>

            <button
              className="primary-button"
              onClick={() => setActivePage("AI Assistant")}
            >
              <span>✦</span> Ask AI Assistant
            </button>
          </div>

          {activePage === "Overview" ? (
            <>
              <div className="metrics-grid">
                {metrics.map((metric) => (
                  <div className="metric-card" key={metric.title}>
                    <div className="metric-top">
                      <span className="metric-title">{metric.title}</span>
                      <div className={`metric-icon ${metric.color}`}>
                        {metric.icon}
                      </div>
                    </div>

                    <h2>{metric.value}</h2>
                    <p>{metric.change}</p>
                  </div>
                ))}
              </div>

              <div className="content-grid">
                <section className="panel quality-panel">
                  <div className="panel-header">
                    <div>
                      <h3>Data Quality Overview</h3>
                      <p>Issues detected across your product catalogs</p>
                    </div>
                    <button
                      className="text-button"
                      onClick={() => setActivePage("Data Quality")}
                    >
                      View all <span>→</span>
                    </button>
                  </div>

                  <div className="quality-list">
                    {qualityItems.map((item) => (
                      <div className="quality-item" key={item.name}>
                        <div className="quality-indicator">
                          <span
                            className={`severity-dot ${item.severity.toLowerCase()}`}
                          />
                        </div>

                        <div className="quality-details">
                          <strong>{item.name}</strong>
                          <span>{item.description}</span>
                        </div>

                        <div className="quality-count">{item.count}</div>

                        <span
                          className={`severity-badge ${item.severity.toLowerCase()}`}
                        >
                          {item.severity}
                        </span>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="panel catalog-panel">
                  <div className="panel-header">
                    <div>
                      <h3>Catalog Distribution</h3>
                      <p>Products by catalog</p>
                    </div>
                  </div>

                  <div className="catalog-chart">
                    <div className="chart-center">
                      <strong>4,574</strong>
                      <span>Total products</span>
                    </div>
                  </div>

                  <div className="catalog-legend">
                    <div>
                      <span className="legend-dot electronics" />
                      <span>Electronics</span>
                      <strong>2,243</strong>
                    </div>
                    <div>
                      <span className="legend-dot appliances" />
                      <span>Home Appliances</span>
                      <strong>2,331</strong>
                    </div>
                  </div>
                </section>
              </div>

              <section className="panel activity-panel">
                <div className="panel-header">
                  <div>
                    <h3>Recent Analysis</h3>
                    <p>Latest catalog intelligence activity</p>
                  </div>

                  <div className="table-search">
                    <span>⌕</span>
                    <input
                      type="text"
                      placeholder="Search activity..."
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </div>
                </div>

                <div className="table-wrapper">
                  <table>
                    <thead>
                      <tr>
                        <th>Analysis</th>
                        <th>Category</th>
                        <th>Records</th>
                        <th>Status</th>
                        <th>Updated</th>
                      </tr>
                    </thead>

                    <tbody>
                      {filteredActivity.map((item) => (
                        <tr key={item.name}>
                          <td>
                            <strong>{item.name}</strong>
                          </td>
                          <td>{item.category}</td>
                          <td>{item.records}</td>
                          <td>
                            <span className="completed-status">
                              <span /> {item.status}
                            </span>
                          </td>
                          <td>{item.time}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {filteredActivity.length === 0 && (
                    <div className="empty-state">No matching activity found.</div>
                  )}
                </div>
              </section>
            </>
          ) : (
            <section className="panel placeholder-panel">
              <div className="placeholder-icon">✦</div>
              <h2>{activePage}</h2>
              <p>
                This section is ready for backend integration. We'll connect it
                to your Python catalog tools and Groq agent next.
              </p>

              {activePage === "AI Assistant" && (
                <button
                  className="primary-button"
                  onClick={() => alert("AI chat will be connected to FastAPI next.")}
                >
                  Start a conversation <span>→</span>
                </button>
              )}
            </section>
          )}

          <footer className="page-footer">
            <span>Philips Catalog Intelligence</span>
            <span>AI-powered catalog monitoring</span>
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;
