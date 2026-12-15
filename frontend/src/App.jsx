import "./App.css";
import { useNavigate } from "react-router-dom";
import { useState, useEffect } from "react";
import { apiRequest } from "./api";

function App() {
  const navigate = useNavigate();
  const [feedback, setFeedback] = useState({
  name: "",
  role: "",
  rating: "",
  message: ""
});

const [reviews, setReviews] = useState([]);
const [feedbackLoading, setFeedbackLoading] = useState(false);
const [feedbackMessage, setFeedbackMessage] = useState("");

useEffect(() => {
  loadReviews();
}, []);

const loadReviews = async () => {
  try {
    const data = await apiRequest("/api/feedback");
    setReviews(data.reviews || []);
  } catch (error) {
    console.error("Unable to load reviews:", error);
  }
};

const handleFeedbackChange = (e) => {
  setFeedback({
    ...feedback,
    [e.target.name]: e.target.value
  });
};

const handleFeedbackSubmit = async (e) => {
  e.preventDefault();
  setFeedbackLoading(true);
  setFeedbackMessage("");

  try {
    const data = await apiRequest("/api/feedback", {
      method: "POST",
      body: JSON.stringify(feedback)
    });

    setFeedbackMessage(data.message);

// Fetch updated reviews after submission
await loadReviews();

setFeedback({
  name: "",
  role: "",
  rating: "",
  message: ""
});
  } catch (error) {
    setFeedbackMessage(error.message);
  } finally {
    setFeedbackLoading(false);
  }
};
  return (
    <div className="app">

      {/* Navbar */}
      <nav className="navbar">
        <div className="logo">
          <span className="logo-icon">B</span>
          <span>BriefReady</span>
        </div>

<div className="nav-links">
  <a href="#about">About</a>
  <a href="#features">Features</a>
  <a href="#how-it-works">How It Works</a>
  <a href="#reviews">Reviews</a>
</div>

        <button onClick={() => navigate("/login")}>
  Get Started
</button>
      </nav>

      {/* Hero Section */}
      <main className="hero">

        <div className="hero-content">

          <div className="badge">
            <span className="status-dot"></span>
            AI-powered project clarity
          </div>

          <h1>
            Stop Guessing.
            <br />
            Start <span>Building.</span>
          </h1>

          <p className="hero-description">
            Turn unclear client requests into structured,
            evidence-backed project briefs. Understand what
            your client really needs before writing a single
            line of code.
          </p>

          <div className="hero-buttons">
            <button
  className="primary-button"
  onClick={() => navigate("/login")}
>
  Get Started <span>→</span>
</button>

            <button className="secondary-button">
              Explore Workflow
            </button>
          </div>

          <div className="hero-note">
            Built for freelancers, developers & small teams.
          </div>

        </div>

        {/* Analysis Preview Card */}
        <div className="preview-wrapper">

          <div className="preview-card">

            <div className="preview-header">
              <div>
                <span className="terminal-dot red"></span>
                <span className="terminal-dot yellow"></span>
                <span className="terminal-dot green"></span>
              </div>

              <span className="preview-label">PROJECT ANALYSIS</span>
            </div>

            <div className="preview-body">

              <div className="project-name">
                <span className="small-label">PROJECT</span>
                <h3>Bakery Website</h3>
              </div>

              <div className="divider"></div>

              <div className="requirement">
                <span className="requirement-icon confirmed">✓</span>
                <div>
                  <strong>Confirmed Requirements</strong>
                  <p>Home, About and Menu pages</p>
                </div>
                <span className="count">04</span>
              </div>

              <div className="requirement">
                <span className="requirement-icon unclear">?</span>
                <div>
                  <strong>Unclear Requirements</strong>
                  <p>"Modern and attractive design"</p>
                </div>
                <span className="count">02</span>
              </div>

              <div className="requirement">
                <span className="requirement-icon missing">!</span>
                <div>
                  <strong>Missing Information</strong>
                  <p>Content and delivery deadline</p>
                </div>
                <span className="count">03</span>
              </div>

              <div className="divider"></div>

              <div className="readiness">
                <div className="readiness-heading">
                  <span>Brief Readiness</span>
                  <strong>6/10</strong>
                </div>

                <div className="progress-bar">
                  <div className="progress-fill"></div>
                </div>

                <p>Some details still need confirmation.</p>
              </div>

            </div>

            <div className="preview-footer">
              <span className="footer-dot"></span>
              Analysis preview · Sample data
            </div>

          </div>

          <div className="glow"></div>

        </div>

      </main>
      {/* About Section */}

<section className="about-section" id="about">

  <div className="about-content">

    <span className="section-tag">WHY BRIEFREADY?</span>

    <h2>
      Great projects start with
      <span> clear communication.</span>
    </h2>

    <p>
      Misunderstood requirements can lead to unnecessary
      revisions, wasted time and frustrated clients.
      BriefReady helps freelancers understand exactly
      what their clients need before development begins.
    </p>

    <div className="about-points">
      <div>✓ Reduce misunderstandings</div>
      <div>✓ Identify missing requirements</div>
      <div>✓ Clarify expectations before development</div>
      <div>✓ Build with greater confidence</div>
    </div>

  </div>

  <div className="about-highlight">
    <span className="highlight-label">OUR PRINCIPLE</span>
    <h3>Clarity First.<br />Code Next.</h3>
    <p>Understand the project before you start building it.</p>
  </div>

</section>
{/* Features Section */}

<section className="features-section" id="features">

  <div className="section-heading">
    <span className="section-tag">WHAT WE OFFER</span>

    <h2>
      Everything you need for <span>project clarity.</span>
    </h2>

    <p>
      Smart tools that help developers turn vague client
      requests into clear, structured project requirements.
    </p>
  </div>

  <div className="features-grid">

    <div className="feature-card">
      <div className="feature-icon purple-feature">01</div>
      <h3>Evidence-backed Requirements</h3>
      <p>
        Every extracted requirement is linked to the
        exact phrase from the client's original request.
      </p>
      <span className="feature-tag">SOURCE VERIFICATION</span>
    </div>

    <div className="feature-card">
      <div className="feature-icon cyan-feature">02</div>
      <h3>Smart Classification</h3>
      <p>
        Automatically organize requirements into
        Confirmed, Unclear and Missing categories.
      </p>
      <span className="feature-tag">AI ANALYSIS</span>
    </div>

    <div className="feature-card">
      <div className="feature-icon yellow-feature">03</div>
      <h3>Prioritized Questions</h3>
      <p>
        Generate relevant client questions categorized
        as Blocker, Important and Nice to have.
      </p>
      <span className="feature-tag">SMART CLARIFICATION</span>
    </div>

    <div className="feature-card">
      <div className="feature-icon green-feature">04</div>
      <h3>Editable Project Brief</h3>
      <p>
        Create a structured project brief and
        deliverables checklist using confirmed details.
      </p>
      <span className="feature-tag">STRUCTURED OUTPUT</span>
    </div>

    <div className="feature-card">
      <div className="feature-icon pink-feature">05</div>
      <h3>Client Answer Collection</h3>
      <p>
        Share clarification questions with clients
        and collect their responses to update the brief.
      </p>
      <span className="feature-tag">CLIENT COLLABORATION</span>
    </div>

    <div className="feature-card">
      <div className="feature-icon orange-feature">06</div>
      <h3>Website Visual Preview</h3>
      <p>
        Generate a visual website mockup based on
        the client's confirmed requirements.
      </p>
      <span className="feature-tag">VISUALIZATION</span>
    </div>

  </div>

</section>
{/* How It Works Section */}

<section className="workflow-section" id="how-it-works">

  <div className="section-heading">
    <span className="section-tag">THE WORKFLOW</span>

    <h2>
      From vague ideas to <span>clear direction.</span>
    </h2>

    <p>
      A simple process that helps developers understand
      exactly what their clients need before development begins.
    </p>
  </div>

  <div className="workflow-grid">

    <div className="workflow-card">
      <span className="step-number">01</span>
      <div className="step-icon purple-icon">01</div>

      <h3>Submit Project Request</h3>

      <p>
        Paste the original project request received from
        your client through chat or email.
      </p>

      <span className="step-label">INPUT</span>
    </div>

    <div className="workflow-card">
      <span className="step-number">02</span>
      <div className="step-icon cyan-icon">02</div>

      <h3>AI Requirements Analysis</h3>

      <p>
        AI identifies confirmed, unclear and missing
        requirements from the original request.
      </p>

      <span className="step-label">ANALYSIS</span>
    </div>

    <div className="workflow-card">
      <span className="step-number">03</span>
      <div className="step-icon yellow-icon">03</div>

      <h3>Ask the Right Questions</h3>

      <p>
        Generate prioritized clarification questions
        to resolve missing project details.
      </p>

      <span className="step-label">CLARIFICATION</span>
    </div>

    <div className="workflow-card">
      <span className="step-number">04</span>
      <div className="step-icon green-icon">04</div>

      <h3>Collect Client Answers</h3>

      <p>
        Share questions with your client and collect
        their answers to update the project brief.
      </p>

      <span className="step-label">CONFIRMATION</span>
    </div>

    <div className="workflow-card">
      <span className="step-number">05</span>
      <div className="step-icon pink-icon">05</div>

      <h3>Generate Visual Preview</h3>

      <p>
        Create a visual website mockup based on the
        client's confirmed answers for approval.
      </p>

      <span className="step-label">VISUALIZATION</span>
    </div>

  </div>

  <div className="workflow-bottom">
    <span className="workflow-line"></span>
    <p>CLARITY FIRST. DEVELOPMENT NEXT.</p>
    <span className="workflow-line"></span>
  </div>

</section>
      {/* Footer Section */}

<footer className="footer-section" id="footer">

  <div className="footer-content">

    <div className="footer-brand">
      <h2>Brief<span>Ready.</span></h2>

      <p>
        Turn unclear client requests into clear,
        structured project requirements.
      </p>
    </div>

    <div className="footer-links">
      <h3>Quick Links</h3>

      <a href="#about">About</a>
      <a href="#features">Features</a>
      <a href="#how-it-works">How It Works</a>
    </div>

    <div className="footer-purpose">
      <h3>Our Purpose</h3>

      <p>
        Clarity before code. Helping freelancers
        understand project requirements before
        development begins.
      </p>
    </div>

  </div>

  <div className="footer-bottom">
    <p>© 2026 BriefReady. All rights reserved.</p>
    <span>Built for better project clarity.</span>
  </div>

  {/* Reviews Section */}

<section className="reviews-section" id="reviews">

  <div className="section-heading">
    <span className="section-tag">USER FEEDBACK</span>

    <h2>
      What people say about <span>BriefReady.</span>
    </h2>

    <p>
      Share your experience and help us make BriefReady better.
    </p>
  </div>

  <div className="reviews-content">

    {/* Review Cards */}

  <div className="reviews-list">
  {reviews.length > 0 ? (
    reviews.map((review) => (
      <div className="review-card" key={review.id}>
        <div className="review-stars">
          {"★".repeat(review.rating)}
          {"☆".repeat(5 - review.rating)}
        </div>

        <p>{review.message}</p>

        <div className="review-user">
          <div className="review-avatar">
            {review.name.charAt(0).toUpperCase()}
          </div>

          <div>
            <h4>{review.name}</h4>
            <span>{review.role}</span>
          </div>
        </div>
      </div>
    ))
  ) : (
    <div className="review-card">
      <h3>Be the first to share your experience!</h3>
      <p>Approved user reviews will appear here.</p>
    </div>
  )}
</div>
    {/* Feedback Form */}

    <div className="feedback-card">

      <h3>Share Your Feedback</h3>

      <p>We would love to hear about your experience.</p>

      <form onSubmit={handleFeedbackSubmit}>

  <label>Your Name</label>
  <input
    type="text"
    name="name"
    value={feedback.name}
    onChange={handleFeedbackChange}
    placeholder="Enter your name"
    maxLength="80"
    required
  />

  <label>Your Role</label>
  <input
    type="text"
    name="role"
    value={feedback.role}
    onChange={handleFeedbackChange}
    placeholder="e.g. Developer, Freelancer"
    maxLength="80"
    required
  />

  <label>Your Rating</label>
  <select
    name="rating"
    value={feedback.rating}
    onChange={handleFeedbackChange}
    required
  >
    <option value="">Select rating</option>
    <option value="5">★★★★★ - Excellent</option>
    <option value="4">★★★★ - Very Good</option>
    <option value="3">★★★ - Good</option>
    <option value="2">★★ - Average</option>
    <option value="1">★ - Needs Improvement</option>
  </select>

  <label>Your Feedback</label>
  <textarea
    name="message"
    value={feedback.message}
    onChange={handleFeedbackChange}
    placeholder="Tell us about your experience..."
    rows="4"
    maxLength="1000"
    required
  />

  {feedbackMessage && (
    <p role="status">{feedbackMessage}</p>
  )}

  <button
    type="submit"
    className="primary-button"
    disabled={feedbackLoading}
  >
    {feedbackLoading ? "Submitting..." : "Submit Feedback →"}
  </button>

</form>
    </div>

  </div>

</section>

</footer>

    </div>
  );
}

export default App;