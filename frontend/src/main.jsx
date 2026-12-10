import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import NewProject from "./NewProject.jsx";
import Analysis from "./Analysis.jsx";
import ClientForm from "./ClientForm.jsx";
import ProjectDetails from "./ProjectDetails.jsx";
import PreviewPage from "./PreviewPage.jsx";

import App from "./App.jsx";
import Workspace from "./Workspace.jsx";


import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route path="/workspace" element={<Workspace />} />
        <Route path="/new-project" element={<NewProject />} />
        <Route path="/analysis" element={<Analysis />} />
        <Route path="/client/:token" element={<ClientForm />} />
        <Route path="/project/:projectId" element={<ProjectDetails />} />
        <Route path="/preview/:token" element={<PreviewPage />} />
      </Routes>
    </BrowserRouter>
);