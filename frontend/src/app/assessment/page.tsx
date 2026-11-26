"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
    Activity,
    ArrowLeft,
    ArrowRight,
    CheckCircle2,
    HeartPulse,
    LoaderCircle,
    ShieldCheck,
} from "lucide-react";

const API_BASE_URL = (
    process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const TOKEN_KEY = "mindlift_access_token";

const OPTIONS = [
    { score: 0, label: "At no time" },
    { score: 1, label: "Some of the time" },
    { score: 2, label: "Less than half of the time" },
    { score: 3, label: "More than half of the time" },
    { score: 4, label: "Most of the time" },
    { score: 5, label: "All of the time" },
];

type AssessmentQuestion = {
    id: string;
    assessment_type: string;
    question_text: string;
    question_order: number;
    min_score: number;
    max_score: number;
    is_required: boolean;
};

type AssessmentCreated = {
    id: string;
    assessment_type: string;
    status: string;
};

type AssessmentResult = {
    assessment_id: string;
    status: string;
    total_score: number;
    percentage_score: number;
    completed_at: string | null;
};

async function readError(response: Response): Promise<string> {
    try {
        const data = await response.json();

        if (typeof data.detail === "string") {
            return data.detail;
        }

        if (Array.isArray(data.detail)) {
            return data.detail
                .map((item: { msg?: string }) => item.msg || "Invalid request")
                .join(", ");
        }

        return "Something went wrong. Please try again.";
    } catch {
        return "Something went wrong. Please try again.";
    }
}

export default function AssessmentPage() {
    const router = useRouter();

    const [token, setToken] = useState("");
    const [questions, setQuestions] = useState<AssessmentQuestion[]>([]);
    const [answers, setAnswers] = useState<Record<string, number>>({});
    const [consentChecked, setConsentChecked] = useState(false);
    const [consentGranted, setConsentGranted] = useState(false);
    const [loading, setLoading] = useState(true);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState("");
    const [currentQuestion, setCurrentQuestion] = useState(0);
    const [result, setResult] = useState<AssessmentResult | null>(null);

    useEffect(() => {
        const accessToken = sessionStorage.getItem(TOKEN_KEY);

        if (!accessToken) {
            router.replace("/login");
            return;
        }

        setToken(accessToken);

        async function loadQuestions() {
            try {
                const response = await fetch(
                    `${API_BASE_URL}/api/v1/assessments/questions`,
                    {
                        headers: {
                            Accept: "application/json",
                            Authorization: `Bearer ${accessToken}`,
                        },
                        cache: "no-store",
                    }
                );

                if (response.status === 401) {
                    sessionStorage.removeItem(TOKEN_KEY);
                    router.replace("/login");
                    return;
                }

                if (!response.ok) {
                    throw new Error(await readError(response));
                }

                const data: AssessmentQuestion[] = await response.json();

                if (!Array.isArray(data) || data.length !== 5) {
                    throw new Error(
                        "The wellbeing questionnaire is not configured correctly."
                    );
                }

                setQuestions(data);
            } catch (err) {
                setError(
                    err instanceof Error
                        ? err.message
                        : "Unable to load the wellbeing questions."
                );
            } finally {
                setLoading(false);
            }
        }

        loadQuestions();
    }, [router]);

    async function startAssessment() {
        if (!token) {
            router.replace("/login");
            return;
        }

        if (!consentChecked) {
            setError("Please read the notice and provide your consent to continue.");
            return;
        }

        setError("");
        setSubmitting(true);

        try {
            const consentResponse = await fetch(
                `${API_BASE_URL}/api/v1/consents/wellness_assessment`,
                {
                    method: "PUT",
                    headers: {
                        Accept: "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                }
            );

            if (consentResponse.status === 401) {
                sessionStorage.removeItem(TOKEN_KEY);
                router.replace("/login");
                return;
            }

            if (!consentResponse.ok) {
                throw new Error(await readError(consentResponse));
            }

            setConsentGranted(true);

            const assessmentResponse = await fetch(
                `${API_BASE_URL}/api/v1/assessments`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Accept: "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({
                        assessment_type: "student_wellbeing",
                    }),
                }
            );

            if (assessmentResponse.status === 401) {
                sessionStorage.removeItem(TOKEN_KEY);
                router.replace("/login");
                return;
            }

            if (!assessmentResponse.ok) {
                throw new Error(await readError(assessmentResponse));
            }

            const assessment: AssessmentCreated =
                await assessmentResponse.json();

            if (!assessment.id) {
                throw new Error("The server did not return an assessment ID.");
            }

            sessionStorage.setItem(
                "mindlift_current_assessment_id",
                assessment.id
            );

            setAnswers({});
            setCurrentQuestion(0);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to start the assessment."
            );
        } finally {
            setSubmitting(false);
        }
    }

    function selectAnswer(questionId: string, score: number) {
        setAnswers((previous) => ({
            ...previous,
            [questionId]: score,
        }));
        setError("");
    }

    async function submitAssessment() {
        if (questions.some((question) => answers[question.id] === undefined)) {
            setError("Please answer all five questions before submitting.");
            return;
        }

        const assessmentId = sessionStorage.getItem(
            "mindlift_current_assessment_id"
        );

        if (!assessmentId) {
            setError("Your assessment session was not found. Please start again.");
            return;
        }

        setSubmitting(true);
        setError("");

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/v1/assessments/${assessmentId}/answers`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Accept: "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({
                        answers: questions.map((question) => ({
                            question_id: question.id,
                            answer_score: answers[question.id],
                        })),
                    }),
                }
            );

            if (response.status === 401) {
                sessionStorage.removeItem(TOKEN_KEY);
                router.replace("/login");
                return;
            }

            if (!response.ok) {
                throw new Error(await readError(response));
            }

            const data: AssessmentResult = await response.json();
            setResult(data);
            sessionStorage.removeItem("mindlift_current_assessment_id");
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to submit your assessment."
            );
        } finally {
            setSubmitting(false);
        }
    }

    function signOut() {
        sessionStorage.removeItem(TOKEN_KEY);
        sessionStorage.removeItem("mindlift_current_assessment_id");
        router.replace("/login");
    }

    const activeQuestion = questions[currentQuestion];
    const answeredCount = Object.keys(answers).length;
    const assessmentStarted = consentGranted &&
        Boolean(sessionStorage.getItem("mindlift_current_assessment_id"));

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
                <div className="flex items-center gap-3 text-slate-600">
                    <LoaderCircle className="h-6 w-6 animate-spin text-teal-700" />
                    Loading your wellbeing assessment...
                </div>
            </main>
        );
    }

    if (result) {
        return (
            <main className="min-h-screen bg-slate-50 px-4 py-10 sm:px-6">
                <div className="mx-auto max-w-2xl rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-10">
                    <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-50">
                        <CheckCircle2 className="h-8 w-8 text-teal-700" />
                    </div>

                    <p className="text-sm font-bold uppercase tracking-widest text-teal-700">
                        Assessment completed
                    </p>

                    <h1 className="mt-3 text-3xl font-bold text-slate-900">
                        Thank you for checking in.
                    </h1>

                    <p className="mt-3 text-slate-600">
                        Your responses have been submitted successfully. Take a moment
                        to reflect on how you have been feeling.
                    </p>

                    <div className="mt-8 rounded-2xl bg-slate-50 p-6">
                        <p className="text-sm font-medium text-slate-500">
                            Your WHO-5 score
                        </p>

                        <p className="mt-2 text-4xl font-bold text-slate-900">
                            {result.total_score}
                            <span className="text-xl font-medium text-slate-500">
                                {" "}/ 25
                            </span>
                        </p>

                        <div
                            className="mt-4 h-3 overflow-hidden rounded-full bg-slate-200"
                            role="progressbar"
                            aria-label="WHO-5 score percentage"
                            aria-valuenow={result.percentage_score}
                            aria-valuemin={0}
                            aria-valuemax={100}
                        >
                            <div
                                className="h-full rounded-full bg-teal-700 transition-all"
                                style={{
                                    width: `${Math.min(
                                        100,
                                        Math.max(0, result.percentage_score)
                                    )}%`,
                                }}
                            />
                        </div>

                        <p className="mt-2 text-sm text-slate-600">
                            {result.percentage_score}% of the maximum score
                        </p>
                    </div>

                    <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-900">
                        This score reflects your self-reported responses. It is
                        informational only and is not a medical diagnosis.
                    </div>

                    <div className="mt-8 flex flex-wrap gap-3">
                        <button
                            onClick={() => router.replace("/dashboard")}
                            className="rounded-xl bg-teal-700 px-5 py-3 font-semibold text-white transition hover:bg-teal-800"
                        >
                            Back to dashboard
                        </button>

                        <button
                            onClick={signOut}
                            className="rounded-xl border border-slate-300 px-5 py-3 font-semibold text-slate-700 transition hover:bg-slate-50"
                        >
                            Sign out
                        </button>
                    </div>
                </div>
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-50 text-slate-900">
            <header className="border-b border-slate-200 bg-white">
                <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
                    <div className="flex items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700">
                            <HeartPulse className="h-6 w-6 text-white" />
                        </div>
                        <div>
                            <p className="font-bold">MindLift AI</p>
                            <p className="text-sm text-slate-500">Student Wellness</p>
                        </div>
                    </div>

                    <button
                        onClick={signOut}
                        className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium hover:bg-slate-50"
                    >
                        Sign out
                    </button>
                </div>
            </header>

            <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 sm:py-12">
                <button
                    onClick={() => router.replace("/dashboard")}
                    className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-teal-700"
                >
                    <ArrowLeft className="h-4 w-4" />
                    Back to dashboard
                </button>

                <section className="rounded-3xl bg-slate-950 p-6 text-white sm:p-9">
                    <div className="flex items-center gap-3">
                        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-700">
                            <Activity className="h-6 w-6" />
                        </div>
                        <p className="text-sm font-bold uppercase tracking-widest text-teal-300">
                            Student wellbeing
                        </p>
                    </div>

                    <h1 className="mt-5 text-3xl font-bold sm:text-4xl">
                        Your wellbeing check-in
                    </h1>

                    <p className="mt-3 max-w-2xl leading-7 text-slate-300">
                        Reflect on how you have been feeling over the past two weeks.
                        Choose the response that best describes your experience.
                    </p>

                    <div className="mt-6 flex items-start gap-3 rounded-xl border border-white/15 bg-white/5 p-4 text-sm leading-6 text-slate-200">
                        <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-teal-300" />
                        Your responses are associated with your account and used to
                        display your assessment result. This questionnaire does not
                        provide a medical diagnosis.
                    </div>
                </section>

                {error && (
                    <div
                        role="alert"
                        className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800"
                    >
                        {error}
                    </div>
                )}

                {!assessmentStarted ? (
                    <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
                        <h2 className="text-xl font-bold">Before you begin</h2>

                        <p className="mt-3 leading-7 text-slate-600">
                            Participation is voluntary. You can choose not to continue.
                            By consenting, you allow MindLift AI to create and store your
                            wellbeing assessment responses so your score can be calculated.
                        </p>

                        <label className="mt-6 flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-4">
                            <input
                                type="checkbox"
                                checked={consentChecked}
                                onChange={(event) => {
                                    setConsentChecked(event.target.checked);
                                    setError("");
                                }}
                                className="mt-1 h-4 w-4 accent-teal-700"
                            />
                            <span className="text-sm leading-6 text-slate-700">
                                I have read the notice above and voluntarily consent to
                                participate in the wellbeing assessment and to the storage
                                of my responses for calculating my result.
                            </span>
                        </label>

                        <button
                            onClick={startAssessment}
                            disabled={submitting || !consentChecked}
                            className="mt-6 inline-flex items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3 font-semibold text-white transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            {submitting ? (
                                <>
                                    <LoaderCircle className="h-5 w-5 animate-spin" />
                                    Preparing assessment...
                                </>
                            ) : (
                                <>
                                    Continue to questions
                                    <ArrowRight className="h-5 w-5" />
                                </>
                            )}
                        </button>
                    </section>
                ) : activeQuestion ? (
                    <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
                        <div className="flex items-center justify-between gap-3">
                            <p className="text-sm font-semibold text-teal-700">
                                Question {currentQuestion + 1} of {questions.length}
                            </p>
                            <p className="text-sm text-slate-500">
                                {answeredCount} of {questions.length} answered
                            </p>
                        </div>

                        <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
                            <div
                                className="h-full rounded-full bg-teal-700 transition-all"
                                style={{
                                    width: `${((currentQuestion + 1) / questions.length) * 100}%`,
                                }}
                            />
                        </div>

                        <h2 className="mt-8 text-xl font-bold leading-8 sm:text-2xl">
                            {activeQuestion.question_text}
                        </h2>

                        <p className="mt-2 text-sm text-slate-500">
                            Select one response.
                        </p>

                        <div className="mt-6 space-y-3">
                            {OPTIONS.filter(
                                (option) =>
                                    option.score >= activeQuestion.min_score &&
                                    option.score <= activeQuestion.max_score
                            ).map((option) => {
                                const selected = answers[activeQuestion.id] === option.score;

                                return (
                                    <button
                                        key={option.score}
                                        type="button"
                                        aria-pressed={selected}
                                        onClick={() =>
                                            selectAnswer(activeQuestion.id, option.score)
                                        }
                                        className={`flex w-full items-center gap-3 rounded-xl border p-4 text-left transition ${selected
                                                ? "border-teal-700 bg-teal-50 ring-1 ring-teal-700"
                                                : "border-slate-200 hover:border-teal-400 hover:bg-slate-50"
                                            }`}
                                    >
                                        <span
                                            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-sm font-semibold ${selected
                                                    ? "border-teal-700 bg-teal-700 text-white"
                                                    : "border-slate-300 text-slate-600"
                                                }`}
                                        >
                                            {option.score}
                                        </span>
                                        <span className="flex-1 text-sm font-medium text-slate-800">
                                            {option.label}
                                        </span>
                                        {selected && (
                                            <CheckCircle2 className="h-5 w-5 text-teal-700" />
                                        )}
                                    </button>
                                );
                            })}
                        </div>

                        <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-6">
                            <button
                                type="button"
                                onClick={() => {
                                    setCurrentQuestion((previous) => Math.max(0, previous - 1));
                                    setError("");
                                }}
                                disabled={currentQuestion === 0 || submitting}
                                className="rounded-xl border border-slate-300 px-4 py-3 font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                            >
                                Previous
                            </button>

                            {currentQuestion < questions.length - 1 ? (
                                <button
                                    type="button"
                                    onClick={() => {
                                        if (answers[activeQuestion.id] === undefined) {
                                            setError("Please select an answer to continue.");
                                            return;
                                        }

                                        setError("");
                                        setCurrentQuestion((previous) => previous + 1);
                                    }}
                                    className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-3 font-semibold text-white transition hover:bg-teal-800"
                                >
                                    Next question
                                    <ArrowRight className="h-5 w-5" />
                                </button>
                            ) : (
                                <button
                                    type="button"
                                    onClick={submitAssessment}
                                    disabled={submitting || answeredCount !== questions.length}
                                    className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-3 font-semibold text-white transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                    {submitting ? (
                                        <>
                                            <LoaderCircle className="h-5 w-5 animate-spin" />
                                            Submitting...
                                        </>
                                    ) : (
                                        <>
                                            Submit assessment
                                            <CheckCircle2 className="h-5 w-5" />
                                        </>
                                    )}
                                </button>
                            )}
                        </div>
                    </section>
                ) : (
                    <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-amber-900">
                        No questions are currently available. Please try again later.
                    </div>
                )}

                <p className="mt-6 text-center text-xs leading-5 text-slate-500">
                    MindLift AI provides self-reflection support, not diagnosis or
                    emergency care. If you feel unsafe or need urgent help, contact
                    local emergency services or a qualified professional.
                </p>
            </div>
        </main>
    );
}
