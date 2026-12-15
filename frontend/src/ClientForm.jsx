import { useParams } from "react-router-dom";
import { useState, useEffect } from "react";
import { API_BASE_URL } from "./api";
import "./ClientForm.css";

function ClientForm() {

    const { token } = useParams();

    const [project, setProject] = useState(null);
    const [answers, setAnswers] = useState({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [submitting, setSubmitting] = useState(false);
    const [submitMessage, setSubmitMessage] = useState("");

    // Fetch project details from backend
    useEffect(() => {

        let cancelled = false;

        const fetchProject = async () => {

            try {

                const response = await fetch(
                   `${API_BASE_URL}/api/client/${token}`
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Unable to load project."
                    );
                }

                if (!cancelled) {
                    setProject(data.project);
                    setAnswers(data.project.answers || {});
                }

            } catch (err) {

                if (!cancelled) {
                    setError(err.message);
                }

            } finally {

                if (!cancelled) {
                    setLoading(false);
                }

            }
        };

        fetchProject();

        return () => {
            cancelled = true;
        };

    }, [token]);


    // Handle answer changes
    const handleAnswerChange = (index, value) => {

        setAnswers(previousAnswers => ({
            ...previousAnswers,
            [index]: value
        }));

    };
    const handleSubmit = async () => {
  const allQuestionsAnswered = project.clarification_questions.every(
    (_, index) => String(answers[index] ?? "").trim() !== ""
);

if (!allQuestionsAnswered) {
    setSubmitMessage("Please answer all questions before submitting.");
    return;
}
    try {
        setSubmitting(true);
        setSubmitMessage("");

        const response = await fetch(
            `${API_BASE_URL}/api/client/${token}/submit`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    answers: answers,
                }),
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Submission failed.");
        }

        setSubmitMessage(data.message);

    } catch (error) {
        setSubmitMessage(error.message);

    } finally {
        setSubmitting(false);
    }
};


    if (loading) {
        return (
            <div className="client-form-page">
                <h2>Loading Project Details...</h2>
            </div>
        );
    }


    if (error) {
        return (
            <div className="client-form-page">
                <h2>Unable to Load Project</h2>
                <p>{error}</p>
            </div>
        );
    }


    if (!project) {
        return (
            <div className="client-form-page">
                <h2>Project Not Found</h2>
            </div>
        );
    }


    return (

        <div className="client-form-page">

            <header className="client-form-header">

                <h2>
                    Brief<span>Ready.</span>
                </h2>

                <span>Client Clarification</span>

            </header>


            <main className="client-form-container">

                <span className="client-form-tag">
                    PROJECT CLARIFICATION
                </span>

                <h1>Let's Understand Your Project Better.</h1>

                <p>
                    Please review your project details and answer
                    the following questions to help us understand
                    your expectations.
                </p>


                {/* Project Details */}

                <section className="client-project-info">

                    <h2>Project Details</h2>

                    <h3>{project.project_name}</h3>

                    <p>
                        {project.client_request}
                    </p>

                </section>


                {/* Clarification Questions */}

                <section className="client-questions">

                    <h2>Clarification Questions</h2>

                    <p>
                        Please answer the following questions.
                    </p>


                    {project.clarification_questions.length === 0 ? (

                        <p>No clarification questions available.</p>

                    ) : (

                        project.clarification_questions.map(
                            (item, index) => (

                                <div
                                    key={index}
                                    className="client-question-card"
                                >

                                    <span>
                                        Question {index + 1}
                                    </span>

                                    <h3>{item.question}</h3>

                                    <p>
                                        Priority: {item.priority}
                                    </p>

                                    <p>{item.reason}</p>

                                    <textarea
                                        placeholder="Enter your answer..."
                                        value={answers[index] || ""}
                                        onChange={(e) =>
                                            handleAnswerChange(
                                                index,
                                                e.target.value
                                            )
                                        }
                                    />

                                </div>

                            )
                        )

                    )}


                    <button
    className="client-submit-btn"
    onClick={handleSubmit}
    disabled={submitting}
>
    {submitting ? "Submitting..." : "Submit Answers"}
</button>

{submitMessage && (
    <p>{submitMessage}</p>
)}

                </section>

            </main>

        </div>

    );

}

export default ClientForm;