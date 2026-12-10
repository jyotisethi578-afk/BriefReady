import { useState } from "react";
import { useNavigate } from "react-router-dom";
import "./NewProject.css";

function NewProject() {

  const navigate = useNavigate();

  const [projectName, setProjectName] = useState("");
  const [clientRequest, setClientRequest] = useState("");
  const [error, setError] = useState("");

  function handleSubmit(event) {
    event.preventDefault();

    if (!projectName.trim() || !clientRequest.trim()) {
      setError("Please fill in both fields before continuing.");
      return;
    }

    let requestId = sessionStorage.getItem("pendingRequestId");

if (!requestId) {
  requestId = crypto.randomUUID();
  sessionStorage.setItem("pendingRequestId", requestId);
}

const projectData = {
  requestId: requestId,
  projectName: projectName.trim(),
  clientRequest: clientRequest.trim(),
  createdAt: new Date().toISOString()
};

    sessionStorage.setItem(
      "briefReadyProject",
      JSON.stringify(projectData)
    );

    navigate("/analysis");
  }

  return (
    <div className="new-project-page">

      <header className="new-project-header">

        <h2>
          Brief<span>Ready.</span>
        </h2>

        <button onClick={() => navigate("/workspace")}>
          ← Back to Workspace
        </button>

      </header>

      <main className="new-project-container">

        <span className="new-project-tag">
          NEW PROJECT
        </span>

        <h1>Create a New Project</h1>

        <p className="new-project-description">
          Start by sharing the project details provided
          by your client. BriefReady will help you
          identify what's clear and what's missing.
        </p>

        <form className="project-form" onSubmit={handleSubmit}>

          <div className="form-group">

            <label htmlFor="project-name">
              Project Name
            </label>

            <input
              type="text"
              id="project-name"
              placeholder="e.g. Bakery Website"
              value={projectName}
              onChange={(event) => {
                setProjectName(event.target.value);
                setError("");
              }}
            />

          </div>

          <div className="form-group">

            <label htmlFor="client-request">
              Client's Original Request
            </label>

            <p className="input-hint">
              Paste the original message received from your client.
            </p>

            <textarea
              id="client-request"
              placeholder="Paste your client's project request here..."
              rows="9"
              value={clientRequest}
              onChange={(event) => {
                setClientRequest(event.target.value);
                setError("");
              }}
            />

          </div>

          {error && (
            <p className="form-message">
              {error}
            </p>
          )}

          <div className="form-actions">

            <button
              type="button"
              className="cancel-btn"
              onClick={() => navigate("/workspace")}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="analyze-btn"
            >
              Analyze Request →
            </button>

          </div>

        </form>

        <div className="privacy-note">
          Your original client request will be preserved
          as the source for requirement analysis.
        </div>

      </main>

    </div>
  );
}

export default NewProject;