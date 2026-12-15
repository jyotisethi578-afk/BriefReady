import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { API_BASE_URL } from "./api";
import "./Analysis.css";

function Analysis() {
  const navigate = useNavigate();

  const [project] = useState(() => {
    const savedProject = sessionStorage.getItem("briefReadyProject");

    return savedProject ? JSON.parse(savedProject) : null;
  });

  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [projectId, setProjectId] = useState(null);
  const [clientToken, setClientToken] = useState("");
  const [copied, setCopied] = useState(false);
  const [duplicateData, setDuplicateData] = useState(null);
  const [allowDuplicate, setAllowDuplicate] = useState(false);

  useEffect(() => {
  if (!project) {
    setLoading(false);
    return;
  }

  let cancelled = false;

  const analyzeProject = async () => {
    try {
      setLoading(true);
      setError("");
      setAnalysis(null);

      const response = await fetch(
        `${API_BASE_URL}/api/analyze`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            requestId: project.requestId,
            projectName: project.projectName,
            clientRequest: project.clientRequest,
             allowDuplicate: allowDuplicate
          }),
        }
      );

      const data = await response.json();

if (response.status === 409 && data.status === "duplicate_found") {
  if (!cancelled) {
    setDuplicateData(data.existing_project);
    setError("");
  }
  return;
}

if (!response.ok) {
  throw new Error(data.message || "Analysis failed.");
}

setDuplicateData(null);
      if (data.status !== "success") {
        throw new Error("Unable to analyze project.");
      }

      if (!cancelled) {
        setAnalysis(data.analysis);
        setProjectId(data.project_id);
        setClientToken(data.client_token);
        setError("");

        sessionStorage.removeItem("pendingRequestId");
      }

    } catch (err) {
      if (!cancelled) {
        setError(err.message || "Backend connection failed.");
      }

    } finally {
      if (!cancelled) {
        setLoading(false);
      }
    }
  };

  analyzeProject();

  return () => {
    cancelled = true;
  };

}, [project, allowDuplicate]);


const clientLink = clientToken
    ? `${window.location.origin}/client/${clientToken}`
    : "";

    const handleCopyLink = async () => {
    try {
        await navigator.clipboard.writeText(clientLink);

        setCopied(true);

        setTimeout(() => {
            setCopied(false);
        }, 2000);

    } catch (error) {
        console.error("Unable to copy link:", error);
    }
};
  if (!project) {
    return (
      <div className="analysis-page">
        <h2>No project found.</h2>

        <button onClick={() => navigate("/new-project")}>
          Create New Project
        </button>
      </div>
    );
  }

  return (
    <div className="analysis-page">

      {/* Header */}

      <header className="analysis-header">
        <h2>
          Brief<span>Ready.</span>
        </h2>

        <button onClick={() => navigate("/workspace")}>
          ← Workspace
        </button>
      </header>

      <main className="analysis-container">

        <span className="analysis-tag">
          PROJECT ANALYSIS
        </span>

        <h1>{project.projectName}</h1>

        <p className="analysis-description">
          Review your project requirements and identify
          what needs clarification before development.
        </p>

        {/* Original Client Request */}

        <section className="original-request">
          <h2>Original Client Request</h2>

          <p>{project.clientRequest}</p>
        </section>

        {/* Loading State */}

        {loading && (
          <div className="analysis-note">
            <h3>Analyzing Your Project...</h3>
            <p>
              Gemini AI is reviewing your requirements.
              Please wait.
            </p>
          </div>
        )}
{/* Duplicate Project Warning */}

{!loading && duplicateData && (
  <section className="original-request">
    <h2>Similar Project Already Exists</h2>

    <p>
      A project with the same name and client request
      already exists in your workspace.
    </p>

    <h3>{duplicateData.name}</h3>

    <div className="form-actions">
      <button
        className="cancel-btn"
        onClick={() =>
          navigate(`/project/${duplicateData.id}`)
        }
      >
        Open Existing Project
      </button>

      <button
        className="analyze-btn"
        onClick={() => setAllowDuplicate(true)}
      >
        Create as New Project
      </button>
    </div>
  </section>
)}
        {/* Error State */}

        {!loading && error && (
          <div className="analysis-note">
            <h3>Analysis Failed</h3>
            <p>{error}</p>

            <button onClick={() => window.location.reload()}>
              Try Again
            </button>
          </div>
        )}

        {/* AI Analysis Results */}

        {!loading && analysis && (
          <>

            {/* Readiness Score */}

            <section className="readiness-section">

              <div>
                <h2>Project Readiness</h2>

                <p>
                  {analysis.readiness_score.confirmed} out of{" "}
                  {analysis.readiness_score.total} key details confirmed.
                </p>
              </div>

              <div className="readiness-status">
                {analysis.readiness_score.percentage}%
              </div>

            </section>

            {/* Requirement Categories */}

            <section className="requirements-grid">

              {/* Confirmed */}

              <div className="requirement-card confirmed-card">

                <h3>
                  Confirmed Requirements (
                  {analysis.confirmed.length})
                </h3>

                {analysis.confirmed.length === 0 ? (
                  <p>No confirmed requirements found.</p>
                ) : (
                  analysis.confirmed.map((item, index) => (
                    <div key={index} className="analysis-item">

                      <h4>{item.item}</h4>

                      <p>
                        Evidence: "{item.evidence}"
                      </p>

                    </div>
                  ))
                )}

              </div>

              {/* Unclear */}

              <div className="requirement-card unclear-card">

                <h3>
                  Unclear Requirements (
                  {analysis.unclear.length})
                </h3>

                {analysis.unclear.length === 0 ? (
                  <p>No unclear requirements found.</p>
                ) : (
                  analysis.unclear.map((item, index) => (
                    <div key={index} className="analysis-item">

                      <h4>{item.item}</h4>

                      <p>{item.reason}</p>

                      <p>
                        Evidence: "{item.evidence}"
                      </p>

                    </div>
                  ))
                )}

              </div>

              {/* Missing */}

              <div className="requirement-card missing-card">

                <h3>
                  Missing Requirements (
                  {analysis.missing.length})
                </h3>

                {analysis.missing.length === 0 ? (
                  <p>No missing requirements found.</p>
                ) : (
                  analysis.missing.map((item, index) => (
                    <div key={index} className="analysis-item">

                      <h4>{item.item}</h4>

                      <p>{item.reason}</p>

                    </div>
                  ))
                )}

              </div>

            </section>

            {/* Key Details */}

            <section className="original-request">

              <h2>Key Project Details</h2>

              {analysis.key_details.map((detail, index) => (
                <div key={index} className="analysis-item">

                  <strong>{detail.key}</strong>

                  <span>
                    {" — "}
                    {detail.status.toUpperCase()}
                  </span>

                </div>
              ))}

            </section>

            {/* Clarification Questions */}

            <section className="original-request">

              <h2>Questions for the Client</h2>

              <p>
                These questions will help clarify the project
                before development begins.
              </p>

              {analysis.clarification_questions.map(
                (item, index) => (
                  <div key={index} className="analysis-item">

                    <h4>
                      {index + 1}. {item.question}
                    </h4>

                    <p>
                      Priority: {item.priority}
                    </p>

                    <p>{item.reason}</p>

                  </div>
                )
              )}

            </section>
          {/* Share Project with Client */}

<section className="original-request">

    <h2>Share Project with Client</h2>

    <p>
        Share this link with your client so they can
        answer the project clarification questions.
    </p>

    <div className="client-link-box">
        <input
            type="text"
            value={clientLink}
            readOnly
        />

        <button
            onClick={handleCopyLink}
            disabled={!clientLink}
        >
            {copied ? "Link Copied!" : "Copy Link"}
        </button>
    </div>

</section>
            <div className="analysis-note">
              AI-generated analysis. Review all requirements
              before making project decisions.
            </div>

          </>
        )}

      </main>

    </div>
  );
}

export default Analysis;