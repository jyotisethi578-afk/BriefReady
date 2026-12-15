
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { API_BASE_URL } from "./api";
import "./ProjectDetails.css";

function ProjectDetails() {
  const { projectId } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [brief, setBrief] = useState(null);

  const [generatingBrief, setGeneratingBrief] = useState(false);
  const [briefError, setBriefError] = useState("");

  const [isEditingBrief, setIsEditingBrief] = useState(false);
  const [savingBrief, setSavingBrief] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [activeSection, setActiveSection] = useState("details");

  // Visual Preview States
  const [generatingPreview, setGeneratingPreview] = useState(false);
  const [previewLink, setPreviewLink] = useState("");
  const [previewError, setPreviewError] = useState("");
  const [copyMessage, setCopyMessage] = useState("");

  const [previewToken, setPreviewToken] = useState("");
  const [downloadingPDF, setDownloadingPDF] = useState(false);
  const [pdfError, setPdfError] = useState("");

  // Fetch project details
  useEffect(() => {
    const fetchProject = async () => {
      try {
        const response = await fetch(
  `${API_BASE_URL}/api/project/${projectId}`,
  {
    credentials: "include",
  }
);

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.message || "Unable to load project.");
        }

        setProject(data.project);
        setBrief(data.project.brief);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchProject();
  }, [projectId]);

  // Generate AI Project Brief
  const handleGenerateBrief = async () => {
    try {
      setGeneratingBrief(true);
      setBriefError("");
      setSaveMessage("");

      const response = await fetch(
       `${API_BASE_URL}/api/project/${projectId}/generate-brief`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({}),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Unable to generate brief.");
      }

      setBrief({
        content: data.brief,
        status: "draft",
      });

      setIsEditingBrief(false);
    } catch (err) {
      setBriefError(err.message);
    } finally {
      setGeneratingBrief(false);
    }
  };
// Generate Visual Preview
const handleGeneratePreview = async () => {
  try {
    setGeneratingPreview(true);
    setPreviewError("");
    setPreviewLink("");

    const response = await fetch(
     `${API_BASE_URL}/api/project/${projectId}/generate-preview`,
      {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Unable to generate preview.");
    }

    const fullLink = `${window.location.origin}${data.preview_url}`;
    setPreviewToken(data.preview_token);

    setPreviewLink(fullLink);

  } catch (err) {
    setPreviewError(err.message);
  } finally {
    setGeneratingPreview(false);
  }
};

// Copy Preview Link
const handleCopyPreviewLink = async () => {
  try {
    await navigator.clipboard.writeText(previewLink);
    setCopyMessage("Preview link copied successfully!");
  } catch (err) {
    setCopyMessage("Unable to copy link. Please copy it manually.");
  }
};
const handleDownloadPDF = async () => {
  let iframe = null;

  try {
    setDownloadingPDF(true);
    setPdfError("");

    if (!previewToken || !previewLink) {
      throw new Error("Please generate the visual preview first.");
    }

    // Step 1: Load preview in a hidden iframe
    iframe = document.createElement("iframe");

    iframe.style.position = "fixed";
    iframe.style.left = "-10000px";
    iframe.style.top = "0";
    iframe.style.width = "1440px";
    iframe.style.height = "1000px";
    iframe.style.border = "0";

    document.body.appendChild(iframe);

    const screenshotData = await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error("Preview loading timed out."));
      }, 30000);

      iframe.onload = async () => {
        try {
          const iframeDoc = iframe.contentDocument;

          const waitForPreview = async () => {
            for (let i = 0; i < 100; i++) {
              const preview = iframeDoc.querySelector(
                ".website-preview"
              );

              const loading = iframeDoc.querySelector(
                ".preview-loading"
              );

              if (preview && !loading) {
                return preview;
              }

              await new Promise(resolve =>
                setTimeout(resolve, 300)
              );
            }

            throw new Error("Preview did not render.");
          };

          const previewElement = await waitForPreview();

          if (iframeDoc.fonts?.ready) {
            await iframeDoc.fonts.ready;
          }

          const images = Array.from(
            previewElement.querySelectorAll("img")
          );

          await Promise.all(
            images.map(img =>
              img.decode().catch(() => {})
            )
          );
          const html2canvas = (await import("html2canvas")).default;
          const canvas = await html2canvas(previewElement, {
            scale: 1.5,
            useCORS: true,
            backgroundColor: "#ffffff",
            logging: false,
            windowWidth: 1440,
          });

          clearTimeout(timeout);

          resolve(canvas.toDataURL("image/png"));

        } catch (error) {
          clearTimeout(timeout);
          reject(error);
        }
      };

      iframe.onerror = () => {
        clearTimeout(timeout);
        reject(new Error("Unable to load visual preview."));
      };

      iframe.src = previewLink;
    });

    // Step 2: Send screenshot to backend
    const response = await fetch(
      `${API_BASE_URL}/api/project/${projectId}/export-pdf`,
      {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          preview_token: previewToken,
          preview_url: previewLink,
          screenshot: screenshotData,
        }),
      }
    );

    if (!response.ok) {
      const result = await response.json();
      throw new Error(
        result.error || "Unable to download PDF."
      );
    }

    // Step 3: Download PDF
    const blob = await response.blob();
    const downloadUrl = window.URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = `BriefReady_Project_${projectId}.pdf`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.URL.revokeObjectURL(downloadUrl);

  } catch (err) {
    setPdfError(err.message);
    console.error("PDF Export Error:", err);

  } finally {
    if (iframe) {
      iframe.remove();
    }

    setDownloadingPDF(false);
  }
};
// Download Project Brief as Markdown
const handleDownloadMarkdown = () => {
  if (!brief?.content) {
    alert("Please generate the project brief first.");
    return;
  }

  const content = brief.content;

  const formatList = (items, field) => {
    if (!items || items.length === 0) {
      return "- Not specified\n";
    }

    return items
      .map(item => `- ${item[field] || item.name || item.requirement || "Not specified"}`)
      .join("\n") + "\n";
  };

  const markdown = `
# ${project.project_name}

## Project Overview

${content.project_overview || "Not specified"}

## Pages / Sections

${formatList(content.pages_or_sections, "name")}

## Features

${formatList(content.features, "name")}

## Design Requirements

${formatList(content.design_requirements, "name")}

## Content Requirements

${formatList(content.content_requirements, "name")}

## Technical Requirements

${formatList(content.technical_requirements, "name")}

## Deadline

${content.deadline?.value || "Not specified"}

## Deliverables

${formatList(content.deliverables, "item")}

## Pending Clarifications

${formatList(content.pending_clarifications, "item")}

## Original Client Request

${project.client_request || "Not available"}

---

Generated by BriefReady.
`;

  const blob = new Blob([markdown], {
    type: "text/markdown;charset=utf-8"
  });

  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = `BriefReady_Project_${projectId}.md`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.URL.revokeObjectURL(url);
};
  // Save or Finalize Brief
  const handleSaveBrief = async (status = "draft") => {
    try {
      setSavingBrief(true);
      setSaveMessage("");

      const response = await fetch(
      `${API_BASE_URL}/api/project/${projectId}/save-brief`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            brief: brief.content,
            status: status,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Unable to save brief.");
      }

      setBrief({
        ...brief,
        status: data.status_value,
      });

      setIsEditingBrief(false);

      setSaveMessage(
        status === "finalized"
          ? "Project brief finalized successfully!"
          : "Project brief saved successfully!"
      );
    } catch (err) {
      setSaveMessage(err.message);
    } finally {
      setSavingBrief(false);
    }
  };

  // Update a field inside a requirement section
  const updateRequirement = (key, index, field, value) => {
    const updatedItems = [...(brief.content[key] || [])];

    updatedItems[index] = {
      ...updatedItems[index],
      [field]: value,
    };

    setBrief({
      ...brief,
      content: {
        ...brief.content,
        [key]: updatedItems,
      },
    });
  };

  // Update deliverables
  const updateDeliverable = (index, field, value) => {
    const updatedItems = [...brief.content.deliverables];

    updatedItems[index] = {
      ...updatedItems[index],
      [field]: value,
    };

    setBrief({
      ...brief,
      content: {
        ...brief.content,
        deliverables: updatedItems,
      },
    });
  };

  // Update pending clarifications
  const updateClarification = (index, field, value) => {
    const updatedItems = [...brief.content.pending_clarifications];

    updatedItems[index] = {
      ...updatedItems[index],
      [field]: value,
    };

    setBrief({
      ...brief,
      content: {
        ...brief.content,
        pending_clarifications: updatedItems,
      },
    });
  };

  // Update deadline
  const updateDeadline = (field, value) => {
    setBrief({
      ...brief,
      content: {
        ...brief.content,
        deadline: {
          ...brief.content.deadline,
          [field]: value,
        },
      },
    });
  };

  // Cancel editing and reload saved brief
  const handleCancelEditing = () => {
    window.location.reload();
  };

  if (loading) {
    return <div className="details-message">Loading project...</div>;
  }

  if (error) {
    return <div className="details-message">{error}</div>;
  }

  if (!project) return null;

  const analysis = project.analysis || {};
  const questions = analysis.clarification_questions || [];
  const responses = project.responses || [];
  const latestAnswers = responses[0]?.answers || {};

  const keyDetails = analysis.key_details || [];

  const answeredCount = Object.values(latestAnswers).filter(
    (answer) => String(answer).trim() !== ""
  ).length;

  const requirementSections = [
    ["Pages / Sections", "pages_or_sections"],
    ["Features", "features"],
    ["Design Requirements", "design_requirements"],
    ["Content Requirements", "content_requirements"],
    ["Technical Requirements", "technical_requirements"],
  ];

  return (
    <div className="details-page">

      {/* Sidebar */}
      <aside className="details-sidebar">
        <h2>
          Brief<span>Ready.</span>
        </h2>

        <button onClick={() => navigate("/workspace")}>
          ← Back to Workspace
        </button>

       <nav className="details-navigation">

  <button
    className={activeSection === "details" ? "active" : ""}
    onClick={() => setActiveSection("details")}
  >
    PROJECT DETAILS
  </button>

  <button
    className={activeSection === "overview" ? "active" : ""}
    onClick={() => setActiveSection("overview")}
  >
    PROJECT OVERVIEW
  </button>

  <button
    className={activeSection === "analysis" ? "active" : ""}
    onClick={() => setActiveSection("analysis")}
  >
    AI ANALYSIS
  </button>

  <button
    className={activeSection === "responses" ? "active" : ""}
    onClick={() => setActiveSection("responses")}
  >
    CLIENT RESPONSES
  </button>

</nav>
      </aside>

      <main className="details-main">

        {/* Header */}
        <header className="details-header">
          <span>PROJECT WORKSPACE / PROJECT #{project.id}</span>
          <span className="details-badge">PROJECT DETAILS</span>
        </header>

        {/* Project Title */}
        {activeSection === "details" && (
        <section className="details-title">
          <span>PROJECT OVERVIEW</span>
          <h1>{project.project_name}</h1>
          <p>
            Created: {new Date(project.created_at).toLocaleString()}
          </p>
        </section>
        )}
{/* Client Review Status */}
{activeSection === "details" && (
  <section className="client-review-status">

    <h2>Client Review Status</h2>

    {project.client_review?.approval_status === "approved" ? (
      <div className="review-approved">
        <h3>✓ Approved</h3>
        <p>The client has approved this website preview.</p>
      </div>
    ) : project.client_review?.approval_status === "changes_requested" ? (
      <div className="review-changes">
        <h3>Changes Requested</h3>
        <p>
          <strong>Client Feedback:</strong>
          <br />
          {project.client_review.client_feedback}
        </p>
      </div>
    ) : (
      <div className="review-pending">
        <h3>Awaiting Client Review</h3>
        <p>The client has not reviewed the preview yet.</p>
      </div>
    )}

  </section>
)}
        {/* Updated Project Brief */}
        {activeSection === "overview" && (
        <section className="details-card brief-section">

          <div className="brief-header">
            <div>
              <span>AI GENERATED DOCUMENT</span>
              <h2>Updated Project Brief</h2>
              <p>
                A structured project brief based on the original request
                and client responses.
              </p>
            </div>

            <button
              onClick={handleGenerateBrief}
              disabled={
                generatingBrief ||
                responses.length === 0 ||
                isEditingBrief
              }
            >
              {generatingBrief
                ? "Generating..."
                : brief
                ? "Regenerate Brief"
                : "Generate Brief"}
            </button>
          </div>

          {briefError && (
            <p className="brief-error">{briefError}</p>
          )}

          {saveMessage && (
            <p className="brief-save-message">{saveMessage}</p>
          )}

          {responses.length === 0 && (
            <p>Waiting for client responses before generating the brief.</p>
          )}

          {!brief && responses.length > 0 && (
            <p>Generate a project brief to get started.</p>
          )}

          {brief && brief.content && (
            <div className="brief-content">

              {/* Edit / Save Buttons */}
              <div className="brief-action-buttons">
                <button
  className="markdown-download-btn"
  onClick={handleDownloadMarkdown}
>
  ↓ Export as Markdown
</button>

                {!isEditingBrief ? (
                  <button
                    className="edit-brief-btn"
                    onClick={() => {
                      setSaveMessage("");
                      setIsEditingBrief(true);
                    }}
                  >
                    Edit Brief
                  </button>

                
                ) : (
                  <>
                    <button
                      className="save-brief-btn"
                      onClick={() => handleSaveBrief("draft")}
                      disabled={savingBrief}
                    >
                      {savingBrief ? "Saving..." : "Save as Draft"}
                    </button>

                    <button
                      className="finalize-brief-btn"
                      onClick={() => handleSaveBrief("finalized")}
                      disabled={savingBrief}
                    >
                      {savingBrief ? "Saving..." : "Finalize Brief"}
                    </button>

                    <button
                      className="cancel-brief-btn"
                      onClick={handleCancelEditing}
                      disabled={savingBrief}
                    >
                      Cancel
                    </button>
                  </>
                )}

              </div>

              {isEditingBrief && (
                <p className="edit-notice">
                  Editing mode: Update the project requirements below.
                </p>
              )}

              {/* Brief Status */}
              <div className="brief-status">
                Status: {brief.status || "Draft"}
              </div>
{/* Visual Preview */}
{brief.status === "finalized" && !isEditingBrief && (
 <div className="visual-preview-section">

  <h3>Client Visual Preview</h3>

  <p>
    Generate a visual website preview based on the finalized project brief.
  </p>

  <button
    className="preview-action-btn generate-preview-btn"
    onClick={handleGeneratePreview}
    disabled={generatingPreview}
  >
    {generatingPreview
      ? "Generating Preview..."
      : "Generate Visual Preview"}
  </button>

  {previewError && (
    <p className="brief-error">{previewError}</p>
  )}

  {previewLink && (
    <div className="preview-link-container">

      <p>Your client preview link:</p>

      <input
        type="text"
        value={previewLink}
        readOnly
      />

      <div className="preview-actions">

        <button
          className="preview-action-btn"
          onClick={handleCopyPreviewLink}
        >
          Copy Client Link
        </button>

        <button
          className="preview-action-btn download-pdf-btn"
          onClick={handleDownloadPDF}
          disabled={downloadingPDF}
        >
          {downloadingPDF
            ? "Generating PDF..."
            : "Download Project PDF"}
        </button>

      </div>

      {pdfError && (
        <p className="brief-error">{pdfError}</p>
      )}

      {copyMessage && <p>{copyMessage}</p>}

    </div>
  )}

</div>
)}
              {/* Project Overview */}
              <h3>Project Overview</h3>

              {isEditingBrief ? (
                <textarea
                  value={brief.content.project_overview || ""}
                  onChange={(e) =>
                    setBrief({
                      ...brief,
                      content: {
                        ...brief.content,
                        project_overview: e.target.value,
                      },
                    })
                  }
                  rows={4}
                  className="brief-edit-input"
                />
              ) : (
                <p>{brief.content.project_overview}</p>
              )}

              {/* Requirement Sections */}
              {requirementSections.map(([title, key]) => (
                <div key={key} className="brief-group">

                  <h3>{title}</h3>

                  {(brief.content[key] || []).length === 0 ? (
                    <p>Not specified yet.</p>
                  ) : (
                    brief.content[key].map((item, index) => (
                      <div className="brief-item" key={index}>

                        {isEditingBrief ? (
                          <>
                            <textarea
                              value={
                                item.name ||
                                item.requirement ||
                                item.item ||
                                item.details ||
                                ""
                              }
                              onChange={(e) =>
                                updateRequirement(
                                  key,
                                  index,
                                  "name",
                                  e.target.value
                                )
                              }
                              rows={2}
                              className="brief-edit-input"
                            />

                            {item.details && (
                              <textarea
                                value={item.details}
                                onChange={(e) =>
                                  updateRequirement(
                                    key,
                                    index,
                                    "details",
                                    e.target.value
                                  )
                                }
                                rows={2}
                                className="brief-edit-input"
                                placeholder="Additional details"
                              />
                            )}

                            <select
                              value={item.status}
                              onChange={(e) =>
                                updateRequirement(
                                  key,
                                  index,
                                  "status",
                                  e.target.value
                                )
                              }
                            >
                              <option value="confirmed">Confirmed</option>
                              <option value="pending_confirmation">
                                Pending Confirmation
                              </option>
                            </select>
                          </>
                        ) : (
                          <>
                            <strong>
                              {item.name ||
                                item.requirement ||
                                item.item ||
                                item.details}
                            </strong>

                            <span className={`detail-status ${item.status}`}>
                              {item.status}
                            </span>

                            {item.details && <p>{item.details}</p>}

                            <small>Source: {item.source}</small>
                          </>
                        )}

                      </div>
                    ))
                  )}

                </div>
              ))}

              {/* Deadline */}
              <h3>Deadline</h3>

              {isEditingBrief ? (
                <div className="brief-item">

                  <input
                    type="text"
                    value={brief.content.deadline.value || ""}
                    onChange={(e) =>
                      updateDeadline("value", e.target.value)
                    }
                    className="brief-edit-input"
                    placeholder="Enter project deadline"
                  />

                  <select
                    value={brief.content.deadline.status}
                    onChange={(e) =>
                      updateDeadline("status", e.target.value)
                    }
                  >
                    <option value="confirmed">Confirmed</option>
                    <option value="pending_confirmation">
                      Pending Confirmation
                    </option>
                  </select>

                </div>
              ) : (
                <p>
                  {brief.content.deadline.value} —{" "}
                  {brief.content.deadline.status}
                </p>
              )}

              {/* Deliverables */}
              <h3>Deliverables</h3>

              {(brief.content.deliverables || []).map((item, index) => (
                <div className="brief-item" key={index}>

                  {isEditingBrief ? (
                    <>
                      <textarea
                        value={item.item || ""}
                        onChange={(e) =>
                          updateDeliverable(index, "item", e.target.value)
                        }
                        rows={2}
                        className="brief-edit-input"
                      />

                      <select
                        value={item.status}
                        onChange={(e) =>
                          updateDeliverable(index, "status", e.target.value)
                        }
                      >
                        <option value="confirmed">Confirmed</option>
                        <option value="pending_confirmation">
                          Pending Confirmation
                        </option>
                      </select>
                    </>
                  ) : (
                    <p>
                      {item.item} — {item.status}
                    </p>
                  )}

                </div>
              ))}

              {/* Pending Clarifications */}
              <h3>Pending Clarifications</h3>

              {(brief.content.pending_clarifications || []).length === 0 ? (
                <p>No pending clarifications.</p>
              ) : (
                brief.content.pending_clarifications.map((item, index) => (
                  <div className="brief-item" key={index}>

                    {isEditingBrief ? (
                      <>
                        <textarea
                          value={item.item || ""}
                          onChange={(e) =>
                            updateClarification(index, "item", e.target.value)
                          }
                          rows={2}
                          className="brief-edit-input"
                          placeholder="Clarification"
                        />

                        <textarea
                          value={item.reason || ""}
                          onChange={(e) =>
                            updateClarification(index, "reason", e.target.value)
                          }
                          rows={2}
                          className="brief-edit-input"
                          placeholder="Reason"
                        />
                      </>
                    ) : (
                      <>
                        <strong>{item.item}</strong>
                        <p>{item.reason}</p>
                      </>
                    )}

                  </div>
                ))
              )}

            </div>
          )}
        </section>
        )}
        {/* Original Request */}
        <section className="details-card">
          <h2>Original Client Request</h2>
          <p>{project.client_request}</p>
        </section>

        {/* Readiness */}
        {activeSection === "analysis" && (
        <section className="readiness-card">
          <div>
            <span>BRIEF READINESS</span>

            <h2>
              {analysis.readiness_score?.percentage ?? 0}%
            </h2>

            <p>
              {analysis.readiness_score?.confirmed ?? 0} out of{" "}
              {analysis.readiness_score?.total ?? 6} key details confirmed
            </p>
          </div>

          <div className="readiness-circle">
            {analysis.readiness_score?.percentage ?? 0}%
          </div>
        </section>
        )}
        {/* Key Details */}
        {activeSection === "responses" && (
        <section className="details-card">
          <h2>Key Project Details</h2>

          <div className="key-details-grid">
            {keyDetails.map((item, index) => (
              <div className="key-detail-item" key={index}>
                <strong>{item.key}</strong>

                <span className={`detail-status ${item.status}`}>
                  {item.status}
                </span>
              </div>
            ))}
          </div>
        </section>
        )}
        {/* AI Analysis */}
        <section className="details-card">
          <h2>AI Requirements Analysis</h2>

          {["confirmed", "unclear", "missing"].map((category) => (
            <div className="requirement-group" key={category}>

              <h3 className={category}>
                {category.toUpperCase()} (
                {(analysis[category] || []).length})
              </h3>

              {(analysis[category] || []).map((item, index) => (
                <div className="requirement-item" key={index}>

                  <strong>{item.item}</strong>

                  {item.evidence && (
                    <p>Evidence: "{item.evidence}"</p>
                  )}

                  {item.reason && (
                    <p>Reason: {item.reason}</p>
                  )}

                </div>
              ))}

            </div>
          ))}
        </section>
{/* Client Question Link */}
<section className="details-card">
  <h2>Client Clarification Link</h2>

  {project.client_token ? (
    <>
      <p>Share this link with your client to collect project details.</p>

      <input
        type="text"
        value={`${window.location.origin}/client/${project.client_token}`}
        readOnly
        style={{ width: "100%", padding: "12px", marginBottom: "12px" }}
      />

      <button
        onClick={() =>
          navigator.clipboard.writeText(
            `${window.location.origin}/client/${project.client_token}`
          )
        }
      >
        Copy Client Link
      </button>
    </>
  ) : (
    <p>Client link is not available for this project.</p>
  )}
</section>
        {/* Client Responses */}
        <section className="details-card">
          <h2>Client Clarification Questions</h2>

          {questions.map((question, index) => {
            const answer = latestAnswers[index];

            return (
              <div className="client-question" key={index}>

                <div>
                  <span className="question-priority">
                    {question.priority}
                  </span>

                  <h3>{question.question}</h3>
                  <p>{question.reason}</p>
                </div>

                <div className="client-answer">
                  <strong>Client Answer:</strong>

                  <p>
                    {answer && String(answer).trim()
                      ? answer
                      : "Waiting for client response"}
                  </p>
                </div>

              </div>
            );
          })}

          {responses.length > 0 && (
            <p className="submission-date">
              Latest submission:{" "}
              {new Date(responses[0].submitted_at).toLocaleString()}
            </p>
          )}

          {responses.length === 0 && (
            <p>No client responses received yet.</p>
          )}

          <p className="answer-summary">
            {answeredCount} of {questions.length} questions answered
          </p>
        </section>

      </main>
    </div>
  );
}

export default ProjectDetails;