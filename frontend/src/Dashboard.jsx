import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "./api";
import "./Workspace.css";
import { useAuth } from "./AuthContext";

function Dashboard() {
  const navigate = useNavigate();
  const { user: authenticatedUser, logout } = useAuth();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showLogoutModal, setShowLogoutModal] = useState(false);
  const [deletingProjectId, setDeletingProjectId] = useState(null);
  const [deleteError, setDeleteError] = useState("");
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedProjectId, setSelectedProjectId] = useState(null);
  useEffect(() => {
    const loadDashboard = async () => {
      try {
       const projectData = await apiRequest("/api/projects");
setProjects(projectData.projects || []);
      } catch (error) {
        navigate("/login");
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
}, [navigate]);
const handleDeleteProject = (event, projectId) => {
  event.stopPropagation();
  setSelectedProjectId(projectId);
  setDeleteError("");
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
      currentProjects.filter((project) => project.id !== selectedProjectId)
    );

    setShowDeleteModal(false);
    setSelectedProjectId(null);
  } catch (error) {
    setDeleteError(error.message);
  } finally {
    setDeletingProjectId(null);
  }
};
 const handleLogout = async () => {
  try {
    await logout();
    navigate("/login");
  } catch (error) {
    alert(error.message);
  }
};

  const pendingProjects = projects.filter(
    (project) => !project.has_response
  ).length;

  const completedProjects = projects.filter(
    (project) => project.has_response
  ).length;

  return (
    <div className="workspace-page">

      <aside className="workspace-sidebar">
        <h2 className="workspace-logo">
          Brief<span>Ready.</span>
        </h2>

        <div className="sidebar-menu">
          <a href="/dashboard">Dashboard</a>
          <a href="#projects">My Projects</a>
          <a href="/profile">My Profile</a>
        </div>

        <div className="sidebar-bottom">
          <p>Clarity Before Code.</p>
        </div>
      </aside>

      <main className="workspace-main">

        <header className="workspace-header">
  <span>MY DASHBOARD</span>

  <div className="user-menu-container">
    <button
      className="user-profile"
      onClick={() => setShowUserMenu(!showUserMenu)}
      aria-label="Open user menu"
    >
      {authenticatedUser?.name?.charAt(0).toUpperCase()}
    </button>

    {showUserMenu && (
      <div className="user-dropdown">
        <button onClick={() => navigate("/profile")}>
          My Profile
        </button>

        <button onClick={() => navigate("/signup")}>
          Add Account
        </button>

       <button onClick={() => {
  setShowUserMenu(false);
  setShowLogoutModal(true);
}}>
  Logout
</button>
      </div>
    )}
  </div>
</header>

        <section className="workspace-welcome">
          <span className="workspace-tag">YOUR DASHBOARD</span>

          <h1>
            Welcome back, <span>{authenticatedUser?.name}.</span>
          </h1>

          <p>
            Manage your projects, track client responses
            and organize your requirements.
          </p>

          <button
            className="create-project-btn"
            onClick={() => navigate("/new-project")}
          >
            + Create New Project
          </button>
        </section>

        <section className="dashboard-stats">

          <div className="stat-card">
  <h3>Total Projects</h3>
  <h1>{loading ? "..." : projects.length}</h1>
</div>

          <div className="stat-card">
  <h3>Pending Responses</h3>
  <h1>{loading ? "..." : pendingProjects}</h1>
</div>

         <div className="stat-card">
  <h3>Responses Received</h3>
  <h1>{loading ? "..." : completedProjects}</h1>
</div>

        </section>

        <section className="projects-section" id="projects">
  <div className="projects-heading">
    <div>
      <h2>My Projects</h2>
      <p>Manage and review your project briefs.</p>
    </div>

   <span className="project-count">
  {loading ? "Loading..." : `${projects.length} Projects`}
</span>
  </div>
         {!loading && projects.length === 0 ? (
            <div className="empty-projects">
              <h3>No projects yet</h3>
              <p>Create your first project to get started.</p>
              <button onClick={() => navigate("/new-project")}>
                Create Your First Project
              </button>
            </div>
          ) : (
            <div className="project-grid">
              {projects.map((project) => (
                <div
                  className="project-card"
                  key={project.id}
                  onClick={() => navigate(`/project/${project.id}`)}
                >
                  <div className="project-card-header">
  <h3>{project.project_name}</h3>

  <button
    className="delete-project-btn"
    onClick={(event) => handleDeleteProject(event, project.id)}
    disabled={deletingProjectId === project.id}
  >
    {deletingProjectId === project.id ? "Deleting..." : "Delete"}
  </button>
</div>

<p>Project ID: {project.id}</p>

                 <span className={project.has_response ? "project-status received" : "project-status pending"}>
  {project.has_response ? "Client Response Received" : "Waiting for Client"}
</span>

{project.has_response && (
  <div className="response-preview">
    <h4>Client Answers</h4>

    {Object.entries(project.answers || {}).map(([questionIndex, answer]) => {
      const question = project.clarification_questions?.[Number(questionIndex)];

      return (
        <div key={questionIndex} className="response-item">
          <p>
            <strong>Question:</strong>{" "}
            {question?.question || `Question ${Number(questionIndex) + 1}`}
          </p>
          <p><strong>Client Answer:</strong> {answer}</p>
          {question && <small>Priority: {question.priority}</small>}
        </div>
      );
    })}

    <small>
  Submitted: {project.submitted_at
    ? new Date(project.submitted_at).toLocaleString()
    : "N/A"}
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
      <p>Are you sure you want to delete this project? This action cannot be undone.</p>

      {deleteError && <p className="delete-error">{deleteError}</p>}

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
{showLogoutModal && (
  <div className="logout-modal-overlay">
    <div className="logout-modal">
      <h2>Logout Confirmation</h2>

      <p>Are you sure you want to logout?</p>

      <div className="logout-modal-actions">
        <button
          className="cancel-logout-btn"
          onClick={() => setShowLogoutModal(false)}
        >
          Cancel
        </button>

        <button
          className="confirm-logout-btn"
          onClick={handleLogout}
        >
          Yes, Logout
        </button>
      </div>
    </div>
  </div>
)}
      </main>
    </div>
  );
}

export default Dashboard;