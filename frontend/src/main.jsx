import React, { Suspense, lazy } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import { AuthProvider } from "./AuthContext.jsx";
import ProtectedRoute from "./ProtectedRoute.jsx";

import "./index.css";

// Lazy-loaded pages
const App = lazy(() => import("./App.jsx"));
const Signup = lazy(() => import("./Signup.jsx"));
const Login = lazy(() => import("./Login.jsx"));
const Dashboard = lazy(() => import("./Dashboard.jsx"));
const Profile = lazy(() => import("./Profile.jsx"));
const NewProject = lazy(() => import("./NewProject.jsx"));
const Analysis = lazy(() => import("./Analysis.jsx"));
const ClientForm = lazy(() => import("./ClientForm.jsx"));
const ProjectDetails = lazy(() => import("./ProjectDetails.jsx"));
const PreviewPage = lazy(() => import("./PreviewPage.jsx"));

ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <AuthProvider>
      <Suspense fallback={<div>Loading...</div>}>
        <Routes>
          <Route path="/" element={<App />} />

          <Route path="/signup" element={<Signup />} />
          <Route path="/login" element={<Login />} />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />

          <Route
            path="/workspace"
            element={<Navigate to="/dashboard" replace />}
          />

          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <Profile />
              </ProtectedRoute>
            }
          />

          <Route
            path="/new-project"
            element={
              <ProtectedRoute>
                <NewProject />
              </ProtectedRoute>
            }
          />

          <Route
            path="/analysis"
            element={
              <ProtectedRoute>
                <Analysis />
              </ProtectedRoute>
            }
          />

          <Route path="/client/:token" element={<ClientForm />} />

          <Route
            path="/project/:projectId"
            element={
              <ProtectedRoute>
                <ProjectDetails />
              </ProtectedRoute>
            }
          />

          <Route path="/preview/:token" element={<PreviewPage />} />
        </Routes>
      </Suspense>
    </AuthProvider>
  </BrowserRouter>
);