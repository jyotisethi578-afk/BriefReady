import React, { useEffect, useState, useRef } from "react";
import html2canvas from "html2canvas";
import { useParams } from "react-router-dom";
import { API_BASE_URL } from "./api";
import "./PreviewPage.css";

function PreviewPage() {
  const { token } = useParams();
  const previewRef = useRef(null);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [reviewStatus, setReviewStatus] = useState("");
  const [feedback, setFeedback] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [reviewMessage, setReviewMessage] = useState("");

  const [pdfExporting, setPdfExporting] = useState(false);
  const [pdfError, setPdfError] = useState("");

  useEffect(() => {
    fetch(`${API_BASE_URL}/api/preview/${token}`)
      .then(async (response) => {
        const result = await response.json();

        if (!response.ok) {
          throw new Error(result.error || "Unable to load preview");
        }

        setData(result);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [token]);
  const capturePreviewScreenshot = async () => {
  if (!previewRef.current) {
    throw new Error("Preview is not ready for screenshot.");
  }

  const canvas = await html2canvas(previewRef.current, {
    scale: 1.5,
    useCORS: true,
    backgroundColor: "#ffffff",
    logging: false,
  });

  return canvas.toDataURL("image/png");
};
const handleDownloadPDF = async () => {
  try {
    setPdfExporting(true);
    setPdfError("");

    const screenshotData = await capturePreviewScreenshot();

    const response = await fetch(
      `${API_BASE_URL}/api/project/${data.project_id}/export-pdf`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          preview_token: token,
          screenshot: screenshotData,
          preview_url: window.location.href,
        }),
      }
    );

    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || "Unable to export PDF.");
    }

    const blob = await response.blob();
    const downloadUrl = window.URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = `BriefReady_Project_${data.project_id}.pdf`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.URL.revokeObjectURL(downloadUrl);

  } catch (err) {
    setPdfError(err.message);
  } finally {
    setPdfExporting(false);
  }
};
const handleReview = async (status) => {
  if (status === "changes_requested" && !feedback.trim()) {
    setReviewMessage("Please enter your feedback first.");
    return;
  }

  try {
    setSubmitting(true);
    setReviewMessage("");

    const response = await fetch(
      `${API_BASE_URL}/api/preview/${token}/review`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          status: status,
          feedback: feedback,
        }),
      }
    );

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || "Unable to submit review.");
    }

    setReviewStatus(status);

    setReviewMessage(
      status === "approved"
        ? "Thank you! You have approved this website preview."
        : "Your change request has been submitted successfully."
    );

  } catch (err) {
    setReviewMessage(err.message);
  } finally {
    setSubmitting(false);
  }
};
  if (loading) return <h2 className="preview-loading">Loading Preview...</h2>;

  if (error) return <h2 className="preview-error">{error}</h2>;

  const preview = data.preview;

  const getName = (item) =>
    typeof item === "string"
      ? item
      : item.name || item.requirement || item.item || "Untitled";

  const pages = preview.pages_or_sections || [];
  const features = preview.features || [];
  const design = preview.design_requirements || [];

  const designText = design
  .map((item) =>
    typeof item === "string"
      ? item
      : `${item.name || ""} ${item.requirement || ""} ${item.details || ""}`
  )
  .join(" ")
  .toLowerCase();

const getTheme = () => {
  const has = (...words) => words.some((word) => designText.includes(word));

  if (has("beige") && has("black")) {
    return {
      primary: "#222222",
      secondary: "#eee5d8",
      cream: "#ffffff",
      text: "#292929",
    };
  }

  if (has("pink")) {
    return {
      primary: "#a83d65",
      secondary: "#f8dce7",
      cream: "#fff8fb",
      text: "#39232d",
    };
  }

  if (has("blue")) {
    return {
      primary: "#244b75",
      secondary: "#dce8f5",
      cream: "#ffffff",
      text: "#26384a",
    };
  }

  if (has("green")) {
    return {
      primary: "#183d32",
      secondary: "#e8ddc4",
      cream: "#f8f5ed",
      text: "#26372f",
    };
  }

  return {
    primary: "#183d32",
    secondary: "#e8ddc4",
    cream: "#f8f5ed",
    text: "#26372f",
  };
};

const theme = getTheme();

  const isPending = (item) =>
    typeof item === "object" &&
    item.status === "pending_confirmation";

  return (
    <div
  className="website-preview"
  ref={previewRef}
  style={{
    "--primary": theme.primary,
    "--secondary": theme.secondary,
    "--cream": theme.cream,
    "--text": theme.text,
  }}
>

      {/* Preview Notice */}
      <div className="preview-notice">
        WEBSITE DESIGN PREVIEW — FOR CLIENT REVIEW
      </div>

      {/* Website Navigation */}
      <nav className="website-navbar">
        <div className="website-logo">
          {preview.project_name}
        </div>

        <div className="website-nav-links">
          {pages.map((page, index) => (
            <a href={`#section-${index}`} key={index}>
              {getName(page)}
            </a>
          ))}
        </div>

        <span className="website-nav-cta">Explore</span>
      </nav>

      {/* Hero Section */}
      <section className="website-hero">

        <div className="hero-content">
          <span className="hero-label">
            WELCOME TO OUR RESTAURANT
          </span>

          <h1>{preview.project_name}</h1>

          <p>{preview.project_overview}</p>

          <a href="#website-menu" className="hero-button">
            Explore Our Menu
          </a>
        </div>

        <div className="hero-visual">
          <div className="food-placeholder">
            <span>Food Image</span>
            <small>Client-provided image will appear here</small>
          </div>
        </div>

      </section>

      {/* Website Sections */}
      <section className="website-sections" id="section-0">

        <span className="section-label">DISCOVER</span>

        <h2>Explore Our Website</h2>

        <div className="website-section-grid">
          {pages.map((page, index) => (
            <div className="website-section-card" key={index}>
              <span>0{index + 1}</span>

              <h3>{getName(page)}</h3>

              <p>
                {typeof page === "object"
                  ? page.details || "Content to be provided by client."
                  : "Content to be provided by client."}
              </p>

              {isPending(page) && (
                <small>Pending confirmation</small>
              )}
            </div>
          ))}
        </div>

      </section>

      {/* Menu Section */}
      <section className="website-menu" id="website-menu">

        <span className="section-label">OUR MENU</span>

        <h2>Discover Our Menu</h2>

        <p>
          Explore the restaurant menu and discover available dishes.
        </p>

        <div className="menu-placeholder-grid">
          {[1, 2, 3].map((item) => (
            <div className="menu-placeholder-card" key={item}>
              <div className="menu-image-placeholder">
                Food Image
              </div>

              <h3>Menu Item {item}</h3>

              <p>Menu details will be provided by the client.</p>
            </div>
          ))}
        </div>

        <small className="preview-disclaimer">
          Illustrative placeholders — actual menu items are not yet provided.
        </small>

      </section>

      {/* Features */}
      <section className="website-features">

        <span className="section-label">WHAT WE OFFER</span>

        <h2>Website Features</h2>

        <div className="feature-grid">
          {features.map((feature, index) => (
            <div className="feature-card" key={index}>
              <h3>{getName(feature)}</h3>

              <p>
                {typeof feature === "object"
                  ? feature.details || "Details to be confirmed."
                  : "Feature details to be confirmed."}
              </p>
            </div>
          ))}
        </div>

      </section>

      {/* Contact Section */}
      <section className="website-contact">

        <div>
          <span className="section-label">GET IN TOUCH</span>

          <h2>We Would Love To Hear From You</h2>

          <p>
            A contact form is planned as part of this website.
          </p>
        </div>

        <div className="contact-form-preview">
          <input placeholder="Your Name" disabled />
          <input placeholder="Your Email" disabled />
          <textarea placeholder="Your Message" disabled />

          <button disabled>Send Message</button>

          <small>Illustrative form — not connected yet.</small>
        </div>

      </section>

      {/* Design Information */}
      <section className="design-information">

        <h2>Design Direction</h2>

        {design.map((item, index) => (
          <span className="design-tag" key={index}>
            {getName(item)}
          </span>
        ))}

      </section>
      {/* PDF Download Section */}
<div className="pdf-download-section">
  <h2>Download Project Document</h2>

  <p>
    Download the finalized project brief with visual preview
    and client review details.
  </p>

  <button
    onClick={handleDownloadPDF}
    disabled={pdfExporting}
  >
    {pdfExporting ? "Generating PDF..." : "Download Project PDF"}
  </button>

  {pdfError && (
    <p className="pdf-error">{pdfError}</p>
  )}
</div>
{/* Client Review Section */}
<section className="client-review">

  <h2>Review Your Website Preview</h2>

  <p>
    Please review the proposed website design and share your decision.
  </p>

  {data.approval_status === "approved" || reviewStatus === "approved" ? (
    <div className="review-success">
      ✓ Website Preview Approved
    </div>
  ) : (
    <>
      <textarea
        placeholder="Tell us what changes you would like..."
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
      />

      <div className="review-buttons">

        <button
          className="approve-button"
          onClick={() => handleReview("approved")}
          disabled={submitting}
        >
          {submitting ? "Submitting..." : "Approve Design"}
        </button>

        <button
          className="changes-button"
          onClick={() => handleReview("changes_requested")}
          disabled={submitting}
        >
          Request Changes
        </button>

      </div>
    </>
  )}

  {reviewMessage && (
    <p className="review-message">{reviewMessage}</p>
  )}

</section>
      {/* Footer */}
      <footer className="website-footer">
        <h2>{preview.project_name}</h2>

        <p>Website design concept created with BriefReady.</p>

        <span>
          Proposed Deadline:{" "}
          {preview.deadline?.value || "Not specified"}
        </span>
      </footer>

    </div>
  );
}

export default PreviewPage;