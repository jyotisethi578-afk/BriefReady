import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { apiRequest } from "./api";
import "./Workspace.css";

function Workspace() {
  const navigate = useNavigate();

  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deletingProjectId, setDeletingProjectId] = useState(null);
  const [deleteError, setDeleteError] = useState("");
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedProjectId, setSelectedProjectId] = useState(null);

  useEffect(() => {
  const fetchProjects = async () => {
    try {
      const data = await apiRequest("/api/projects");
      setProjects(data.projects || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  fetchProjects();
}, []);

const handleDeleteProject = (event, projectId) => {
  event.stopPropagation();
  setSelectedProjectId(projectId);
  setShowDeleteModal(true);
};

const confirmDeleteProject = async () => {
  try {
    setDeletingProjectId(selectedProjectId);
    setDeleteError("");

    await apiRequest(`/api/project/${selectedProjectId}/delete`, {
      method: "DELETE",
    });

    setProjects((currentProjects) =>
      currentProjects.filter(
        (project) => project.id !== selectedProjectId
      )
    );

    setShowDeleteModal(false);
    setSelectedProjectId(null);

  } catch (err) {
    setDeleteError(err.message);
  } finally {
    setDeletingProjectId(null);
  }
};
  return (
    <div className="workspace-page">

      <aside className="workspace-sidebar">
        <h2 className="workspace-logo">
          Brief<span>Ready.</span>
        </h2>

        <div className="sidebar-menu">
          <a href="/">Home</a>
          <a href="#projects">My Projects</a>
        </div>

        <div className="sidebar-bottom">
          <p>Clarity Before Code.</p>
        </div>
      </aside>

      <main className="workspace-main">

        <header className="workspace-header">
          <span>MY WORKSPACE</span>
          <div className="user-profile">U</div>
        </header>

        <section className="workspace-welcome">

          <span className="workspace-tag">
            PROJECT WORKSPACE
          </span>

          <h1>
            Welcome to your <span>Workspace.</span>
          </h1>

          <p>
            Organize client requirements, clarify project
            details and turn ideas into structured briefs.
          </p>

          <button
            className="create-project-btn"
            onClick={() => navigate("/new-project")}
          >
            + Create New Project
          </button>

        </section>

        <section className="projects-section" id="projects">

          <div className="projects-heading">
            <div>
              <h2>Your Projects</h2>
              <p>Manage and review your project briefs.</p>
            </div>

            <span className="project-count">
              {projects.length} Projects
            </span>
          </div>

          {loading && <p>Loading projects...</p>}

          {error && <p>{error}</p>}
          {deleteError && (
  <p className="delete-error">
    {deleteError}
  </p>
)}

          {!loading && !error && projects.length === 0 && (
            <div className="empty-projects">
              <div className="empty-icon">+</div>
              <h3>No projects yet</h3>
              <p>
                Start by creating your first project.
                Your analyzed briefs will appear here.
              </p>
              <button onClick={() => navigate("/new-project")}>
                Create Your First Project
              </button>
            </div>
          )}

          {!loading && !error && projects.length > 0 && (
            <div className="project-grid">

              {projects.map((project) => (
  <div
    className="project-card"
    key={project.id}
    onClick={() => navigate(`/project/${project.id}`)}
    style={{ cursor: "pointer" }}
  >
    <div className="project-card-header">
      <h3>{project.project_name}</h3>

      <button
        className="delete-project-btn"
        onClick={(event) =>
          handleDeleteProject(event, project.id)
        }
        disabled={deletingProjectId === project.id}
      >
        {deletingProjectId === project.id
          ? "Deleting..."
          : "Delete"}
      </button>
    </div>

                  <p>Project ID: {project.id}</p>

                  <span className={
                    project.has_response
                      ? "project-status received"
                      : "project-status pending"
                  }>
                    {project.has_response
                      ? "Client Response Received"
                      : "Waiting for Client"}
                  </span>

                  {project.has_response && (
                    <div className="response-preview">
                      <h4>Client Answers</h4>

                      {Object.entries(project.answers).map(
  ([questionIndex, answer]) => {

    const question =
      project.clarification_questions?.[
        Number(questionIndex)
      ];

    return (
      <div key={questionIndex} className="response-item">

        <p>
          <strong>Question:</strong>{" "}
          {question?.question || `Question ${Number(questionIndex) + 1}`}
        </p>

        <p>
          <strong>Client Answer:</strong> {answer}
        </p>

        {question && (
          <small>
            Priority: {question.priority}
          </small>
        )}

      </div>
    );
  }
)}

                      <small>
                        Submitted: {new Date(
                          project.submitted_at
                        ).toLocaleString()}
                      </small>
                    </div>
                  )}

                </div>
              ))}

            </div>
          )}

        </section>
{showDeleteModal && (
  <div className="delete-modal-overlay">
    <div className="delete-modal">

      <h2>Delete Project?</h2>

      <p>
        Are you sure you want to delete this project?
        This action cannot be undone.
      </p>

      <div className="delete-modal-actions">

        <button
          className="cancel-delete-btn"
          onClick={() => {
            setShowDeleteModal(false);
            setSelectedProjectId(null);
          }}
          disabled={deletingProjectId !== null}
        >
          Cancel
        </button>

        <button
          className="confirm-delete-btn"
          onClick={confirmDeleteProject}
          disabled={deletingProjectId !== null}
        >
          {deletingProjectId !== null ? "Deleting..." : "Delete"}
        </button>

      </div>
    </div>
  </div>
)}
      </main>
    </div>
  );
}

export default Workspace;