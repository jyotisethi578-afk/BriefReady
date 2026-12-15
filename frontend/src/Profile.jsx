import React, { useState, useEffect } from "react";
import { apiRequest } from "./api";
import "./Auth.css";
import { useAuth } from "./AuthContext";
import "./Profile.css";

function Profile() {
  const { user: authenticatedUser, setUser } = useAuth();
  const [name, setName] = useState(authenticatedUser?.name || "");
  const [phoneNumber, setPhoneNumber] = useState(authenticatedUser?.phone_number || "");
  const [bio, setBio] = useState(authenticatedUser?.bio || "");
  const [college, setCollege] = useState(authenticatedUser?.college || "");
  const [activeTab, setActiveTab] = useState("overview");
  useEffect(() => {
  if (authenticatedUser) {
    setName(authenticatedUser.name || "");
    setPhoneNumber(authenticatedUser.phone_number || "");
    setBio(authenticatedUser.bio || "");
    setCollege(authenticatedUser.college || "");
  }
}, [authenticatedUser]);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordLoading, setPasswordLoading] = useState(false);

  const handleUpdate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage("");

    try {
      await apiRequest("/api/profile/update", {
        method: "PUT",
        body: JSON.stringify({
  name,
  phone_number: phoneNumber,
  bio,
  college
}),
      });
      setUser((currentUser) => ({
  ...currentUser,
  name: name.trim(),
  phone_number: phoneNumber.trim(),
  bio: bio.trim(),
  college: college.trim()
}));

      setMessage("Profile updated successfully!");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  };
const handlePasswordChange = async (e) => {
  e.preventDefault();
  setPasswordLoading(true);
  setPasswordMessage("");

  try {
    const data = await apiRequest("/api/profile/change-password", {
      method: "PUT",
      body: JSON.stringify({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword
      })
    });

    setPasswordMessage(data.message);

    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");

  } catch (error) {
    setPasswordMessage(error.message);
  } finally {
    setPasswordLoading(false);
  }
};
 return (
  <div className="profile-page">

    <div className="profile-header">
      <h1>Account Settings</h1>
      <p>Manage your personal information and account preferences.</p>
    </div>

    <div className="profile-layout">

      <aside className="profile-sidebar">
        <h3>Settings</h3>

        <div className="profile-nav">
          <button
            className={activeTab === "overview" ? "active" : ""}
            onClick={() => setActiveTab("overview")}
          >
            Overview
          </button>

          <button
            className={activeTab === "personal" ? "active" : ""}
            onClick={() => setActiveTab("personal")}
          >
            Personal Information
          </button>

          <button
            className={activeTab === "security" ? "active" : ""}
            onClick={() => setActiveTab("security")}
          >
            Security
          </button>
        </div>
      </aside>

      <main className="profile-content">

        {activeTab === "overview" && (
          <div>
            <h2>Profile Overview</h2>

            <div className="profile-avatar">
              {name.charAt(0).toUpperCase()}
            </div>

            <h3>{authenticatedUser?.name}</h3>
            <p>{authenticatedUser?.email}</p>
            <p>Account Status: Active</p>
          </div>
        )}

        {activeTab === "personal" && (
          <div>
            <h2>Personal Information</h2>

            <form onSubmit={handleUpdate}>
              <label>Full Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />

              <label>Email Address</label>
              <input
                type="email"
                value={authenticatedUser?.email || ""}
                disabled
              />

                <label>Phone Number</label>
                <input
                type="tel"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="Enter your phone number"
                />
                <label>About Me</label>
                <textarea
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Write something about yourself..."
                rows="4"
                maxLength={500}
                />

                <label>College / Organization</label>
                <input
                type="text"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                placeholder="Enter your college or organization"
                />

              <button type="submit" disabled={loading}>
                {loading ? "Updating..." : "Save Changes"}
              </button>

              {message && <p>{message}</p>}
            </form>
          </div>
        )}

        {activeTab === "security" && (
  <div>
    <h2>Security Settings</h2>
    <p>Keep your account secure by updating your password.</p>

    <form onSubmit={handlePasswordChange}>
      <label>Current Password</label>
      <input
        type="password"
        value={currentPassword}
        onChange={(e) => setCurrentPassword(e.target.value)}
        placeholder="Enter current password"
        required
      />

      <label>New Password</label>
      <input
        type="password"
        value={newPassword}
        onChange={(e) => setNewPassword(e.target.value)}
        placeholder="Enter new password"
        minLength={8}
        required
      />

      <label>Confirm New Password</label>
      <input
        type="password"
        value={confirmPassword}
        onChange={(e) => setConfirmPassword(e.target.value)}
        placeholder="Confirm new password"
        minLength={8}
        required
      />

      <button type="submit" disabled={passwordLoading}>
        {passwordLoading ? "Updating..." : "Change Password"}
      </button>

      {passwordMessage && <p>{passwordMessage}</p>}
    </form>
  </div>
)}
      </main>
    </div>
  </div>
);
}

export default Profile;