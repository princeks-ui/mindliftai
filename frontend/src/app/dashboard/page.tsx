"use client";

import {
    useCallback,
    useEffect,
    useMemo,
    useState,
    type ReactNode,
} from "react";
import { useRouter } from "next/navigation";

import Link from "next/link";
import {
    HeartPulse,
    ScanFace,
    ClipboardCheck,
    LogOut,
    ShieldCheck,
    ArrowRight,
    Activity,
    CalendarDays,
    CheckCircle2,
    Clock3,
    RefreshCw,
    LoaderCircle,
    TrendingUp,
    X,
    BarChart3,
    Info,
    ChevronLeft,
    ChevronRight,
} from "lucide-react";
import {
    CartesianGrid,
    Line,
    LineChart,
    ResponsiveContainer,
    Tooltip,
    XAxis,
    YAxis,
} from "recharts";

const API_BASE_URL = (
    process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const TOKEN_KEY = "mindlift_access_token";
const PAGE_SIZE = 5;
const TREND_LIMIT = 100;

interface UserProfile {
    id: string;
    email: string;
    full_name: string;
    role: string;
    is_active: boolean;
    is_verified: boolean;
}

interface Assessment {
    id: string;
    assessment_type: string;
    status: string;
    total_score: number | null;
    completed_at: string | null;
    created_at: string;
    updated_at?: string;
}

interface AssessmentAnswer {
    id: string;
    question_id: string;
    question_text: string;
    question_order: number;
    answer_score: number;
    answered_at: string;
}

interface AssessmentDetail extends Assessment {
    answers: AssessmentAnswer[];
}

interface AssessmentListResponse {
    items: Assessment[];
    total: number;
    limit: number;
    offset: number;
}

interface TrendPoint {
    label: string;
    score: number;
    assessmentId: string;
}

interface EmotionResult {
    id: string;
    modality: "facial" | "voice";
    result_data: {
        signals?: Record<string, number>;
        predictions?: { label: string; score: number }[];
    };
    model_name: string;
    created_at: string;
}

interface EmotionDashboardResponse {
    facial: EmotionResult | null;
    voice: EmotionResult | null;
}

function formatDate(
    dateString: string | null | undefined
): string {
    if (!dateString) return "Date unavailable";

    const date = new Date(dateString);

    if (Number.isNaN(date.getTime())) {
        return "Date unavailable";
    }

    return new Intl.DateTimeFormat("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
    }).format(date);
}

function getStatusLabel(status: string): string {
    return status.replace(/_/g, " ").replace(/\b\w/g, (letter) =>
        letter.toUpperCase()
    );
}

function isCompleted(assessment: Assessment): boolean {
    return assessment.status.toLowerCase() === "completed";
}

function getPercentage(score: number | null): number | null {
    if (
        score === null ||
        !Number.isFinite(score) ||
        score < 0 ||
        score > 25
    ) {
        return null;
    }

    return Math.round((score / 25) * 100);
}

function getAssessmentDate(assessment: Assessment): string {
    return assessment.completed_at || assessment.created_at;
}

function sortNewestFirst(items: Assessment[]): Assessment[] {
    return [...items].sort(
        (a, b) =>
            new Date(getAssessmentDate(b)).getTime() -
            new Date(getAssessmentDate(a)).getTime()
    );
}

export default function DashboardPage() {
    const router = useRouter();

    const [user, setUser] = useState<UserProfile | null>(null);

    // Current page of assessment history.
    const [assessments, setAssessments] = useState<Assessment[]>([]);
    const [totalAssessments, setTotalAssessments] = useState(0);
    const [page, setPage] = useState(0);

    // Recent assessments are loaded separately for the trend chart.
    const [trendAssessments, setTrendAssessments] = useState<Assessment[]>([]);
    const [emotionResults, setEmotionResults] = useState<EmotionDashboardResponse>({ facial: null, voice: null });
    const [emotionHistory, setEmotionHistory] = useState<EmotionResult[]>([]);
    const [emotionError, setEmotionError] = useState("");

    const [loading, setLoading] = useState(true);
    const [historyLoading, setHistoryLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);

    const [error, setError] = useState("");
    const [historyError, setHistoryError] = useState("");
    const [trendError, setTrendError] = useState("");

    const [selectedAssessment, setSelectedAssessment] =
        useState<Assessment | null>(null);
    const [detailLoading, setDetailLoading] = useState(false);
    const [detailError, setDetailError] = useState("");
    const [detailAssessment, setDetailAssessment] =
        useState<AssessmentDetail | null>(null);

    const totalPages = Math.ceil(totalAssessments / PAGE_SIZE);
    const firstRecord = totalAssessments === 0 ? 0 : page * PAGE_SIZE + 1;
    const lastRecord = Math.min((page + 1) * PAGE_SIZE, totalAssessments);

    const loadDashboard = useCallback(
        async (requestedPage: number, showRefresh = false) => {
            if (showRefresh) {
                setRefreshing(true);
            } else {
                setLoading(true);
            }

            setHistoryLoading(true);
            setError("");
            setHistoryError("");
            setTrendError("");

            try {
                const token = sessionStorage.getItem(TOKEN_KEY);

                if (!token) {
                    router.replace("/login");
                    return;
                }

                const headers = {
                    Accept: "application/json",
                    Authorization: `Bearer ${token}`,
                };

                const profileResponse = await fetch(
                    `${API_BASE_URL}/api/v1/auth/me`,
                    {
                        headers,
                        cache: "no-store",
                    }
                );

                if (
                    profileResponse.status === 401 ||
                    profileResponse.status === 403
                ) {
                    sessionStorage.removeItem(TOKEN_KEY);
                    router.replace("/login");
                    return;
                }

                if (!profileResponse.ok) {
                    throw new Error("Unable to load your profile.");
                }

                const profile: UserProfile = await profileResponse.json();
                setUser(profile);
                setLoading(false);

                // Load the latest persisted facial/voice results and recent history.
                try {
                    const [emotionResponse, emotionHistoryResponse] = await Promise.all([
                        fetch(`${API_BASE_URL}/api/v1/emotion-results/dashboard`, { headers, cache: "no-store" }),
                        fetch(`${API_BASE_URL}/api/v1/emotion-results/history?limit=10`, { headers, cache: "no-store" }),
                    ]);
                    if (emotionResponse.status === 401 || emotionResponse.status === 403 || emotionHistoryResponse.status === 401 || emotionHistoryResponse.status === 403) {
                        sessionStorage.removeItem(TOKEN_KEY);
                        router.replace("/login");
                        return;
                    }
                    if (!emotionResponse.ok || !emotionHistoryResponse.ok) {
                        throw new Error("Emotion results are temporarily unavailable.");
                    }
                    const emotionData: EmotionDashboardResponse = await emotionResponse.json();
                    const historyData: EmotionResult[] = await emotionHistoryResponse.json();
                    setEmotionResults(emotionData);
                    setEmotionHistory(Array.isArray(historyData) ? historyData : []);
                    setEmotionError("");
                } catch (emotionErr) {
                    setEmotionError(emotionErr instanceof Error ? emotionErr.message : "Unable to load face and voice results.");
                    setEmotionResults({ facial: null, voice: null });
                    setEmotionHistory([]);
                }

                // Fetch the requested history page.
                const historyUrl =
                    `${API_BASE_URL}/api/v1/assessments` +
                    `?limit=${PAGE_SIZE}&offset=${requestedPage * PAGE_SIZE}`;

                const historyResponse = await fetch(historyUrl, {
                    headers,
                    cache: "no-store",
                });

                if (
                    historyResponse.status === 401 ||
                    historyResponse.status === 403
                ) {
                    sessionStorage.removeItem(TOKEN_KEY);
                    router.replace("/login");
                    return;
                }

                if (!historyResponse.ok) {
                    throw new Error("Unable to load assessment history.");
                }

                const historyData: AssessmentListResponse =
                    await historyResponse.json();

                if (
                    !historyData ||
                    !Array.isArray(historyData.items) ||
                    typeof historyData.total !== "number"
                ) {
                    throw new Error(
                        "The assessment history response is invalid."
                    );
                }

                const safeTotal = Math.max(0, historyData.total);
                const calculatedTotalPages = Math.ceil(
                    safeTotal / PAGE_SIZE
                );

                // If records were deleted and the current page no longer
                // exists, go back to the last valid page.
                if (
                    calculatedTotalPages > 0 &&
                    requestedPage >= calculatedTotalPages
                ) {
                    setTotalAssessments(safeTotal);
                    setPage(calculatedTotalPages - 1);
                    return;
                }

                setPage(requestedPage);
                setTotalAssessments(safeTotal);
                setAssessments(sortNewestFirst(historyData.items));

                // Load up to the latest 100 records separately for the chart.
                // Pagination of the history does not change the chart data.
                try {
                    const trendResponse = await fetch(
                        `${API_BASE_URL}/api/v1/assessments?limit=${TREND_LIMIT}&offset=0`,
                        {
                            headers,
                            cache: "no-store",
                        }
                    );

                    if (
                        trendResponse.status === 401 ||
                        trendResponse.status === 403
                    ) {
                        sessionStorage.removeItem(TOKEN_KEY);
                        router.replace("/login");
                        return;
                    }

                    if (!trendResponse.ok) {
                        throw new Error("Unable to load trend data.");
                    }

                    const trendResult: AssessmentListResponse =
                        await trendResponse.json();

                    if (!Array.isArray(trendResult.items)) {
                        throw new Error("Invalid trend data.");
                    }

                    setTrendAssessments(sortNewestFirst(trendResult.items));
                    setTrendError("");
                } catch {
                    setTrendError(
                        "The wellbeing trend is temporarily unavailable."
                    );
                    setTrendAssessments([]);
                }
            } catch (err) {
                const message =
                    err instanceof Error
                        ? err.message
                        : "Unable to load dashboard data.";

                setError(message);
            } finally {
                setLoading(false);
                setHistoryLoading(false);
                setRefreshing(false);
            }
        },
        [router]
    );

    useEffect(() => {
        void loadDashboard(0);

        // Run the initial dashboard load once when the page mounts.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    const completedOnCurrentPage = useMemo(
        () => assessments.filter(isCompleted).length,
        [assessments]
    );

    const completedTrendAssessments = useMemo(
        () => trendAssessments.filter(isCompleted),
        [trendAssessments]
    );

    const latestCompleted = completedTrendAssessments[0] ?? null;



    const previousCompleted = completedTrendAssessments[1] ?? null;

    const latestScore = latestCompleted?.total_score ?? null;
    const previousScore = previousCompleted?.total_score ?? null;

    const scoreDifference =
        latestScore !== null && previousScore !== null
            ? latestScore - previousScore
            : null;

    const scoreComparison =
        scoreDifference === null
            ? "not_available"
            : scoreDifference > 0
                ? "improved"
                : scoreDifference < 0
                    ? "declined"
                    : "unchanged";

    const latestPercentage = latestCompleted
        ? getPercentage(latestCompleted.total_score)
        : null;

    const trendData = useMemo<TrendPoint[]>(() => {
        return completedTrendAssessments
            .filter(
                (assessment) =>
                    assessment.total_score !== null &&
                    getPercentage(assessment.total_score) !== null
            )
            .slice()
            .sort(
                (a, b) =>
                    new Date(getAssessmentDate(a)).getTime() -
                    new Date(getAssessmentDate(b)).getTime()
            )
            .map((assessment) => ({
                label: formatDate(getAssessmentDate(assessment)),
                score: assessment.total_score as number,
                assessmentId: assessment.id,
            }));
    }, [completedTrendAssessments]);

    async function handleViewDetails(assessment: Assessment) {
        setSelectedAssessment(assessment);
        setDetailAssessment(null);
        setDetailError("");
        setDetailLoading(true);

        try {
            const token = sessionStorage.getItem(TOKEN_KEY);

            if (!token) {
                router.replace("/login");
                return;
            }

            const response = await fetch(
                `${API_BASE_URL}/api/v1/assessments/${assessment.id}`,
                {
                    headers: {
                        Accept: "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    cache: "no-store",
                }
            );

            if (response.status === 401 || response.status === 403) {
                sessionStorage.removeItem(TOKEN_KEY);
                router.replace("/login");
                return;
            }

            if (!response.ok) {
                throw new Error(
                    "Unable to load assessment details. Please try again."
                );
            }

            const data: AssessmentDetail = await response.json();

            if (!Array.isArray(data.answers)) {
                throw new Error(
                    "Assessment details response does not contain valid answers."
                );
            }

            setDetailAssessment(data);

        } catch (err) {
            setDetailError(
                err instanceof Error
                    ? err.message
                    : "Unable to load assessment details."
            );
        } finally {
            setDetailLoading(false);
        }
    }

    function handleCloseDetails() {
        setSelectedAssessment(null);
        setDetailAssessment(null);
        setDetailError("");
    }

    function handleLogout() {
        sessionStorage.removeItem(TOKEN_KEY);
        sessionStorage.removeItem("mindlift_current_assessment_id");
        router.replace("/login");
    }

    function handlePageChange(nextPage: number) {
        if (
            nextPage < 0 ||
            nextPage >= totalPages ||
            nextPage === page ||
            historyLoading
        ) {
            return;
        }

        void loadDashboard(nextPage);
    }

    function handleRefresh() {
        void loadDashboard(page, true);
    }

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-50">
                <div className="flex items-center gap-3 text-sm text-slate-600">
                    <LoaderCircle className="h-5 w-5 animate-spin text-teal-700" />
                    Loading your dashboard...
                </div>
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-50 text-slate-900">
            {/* Header */}
            <header className="border-b border-slate-200 bg-white">
                <div className="mx-auto flex w-full max-w-[1800px] items-center justify-between px-5 py-4 sm:px-8">
                    <button
                        type="button"
                        onClick={handleRefresh}
                        aria-label="Refresh dashboard"
                        title="Refresh dashboard"
                        disabled={refreshing}
                        className="group flex items-center gap-3 rounded-xl text-left transition hover:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-4 disabled:cursor-wait"
                    >
                        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-white">
                            <HeartPulse size={22} />
                        </div>

                        <div>
                            <p className="font-bold text-slate-950">
                                MindLift <span className="text-teal-700">AI</span>
                            </p>
                            <p className="text-xs text-slate-500">
                                Student Wellness
                            </p>
                        </div>
                    </button>

                    <button
                        onClick={handleLogout}
                        className="group inline-flex items-center gap-2.5 rounded-xl border border-teal-200 bg-teal-50 px-4 py-2.5 text-sm font-semibold text-teal-800 shadow-sm shadow-teal-900/5 transition duration-200 hover:-translate-y-0.5 hover:border-teal-300 hover:bg-teal-100 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 active:translate-y-0 disabled:cursor-not-allowed"
                    >
                        <LogOut size={17} className="transition-transform duration-200 group-hover:translate-x-0.5" />
                        Sign out
                    </button>
                </div>
            </header>

            <div className="mx-auto w-full max-w-[1800px] px-5 py-8 sm:px-8 lg:px-10 xl:px-12">
                {error && (
                    <div
                        role="alert"
                        className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
                    >
                        {error}
                        <button
                            onClick={() => void loadDashboard(page, true)}
                            className="ml-3 font-bold underline"
                        >
                            Retry
                        </button>
                    </div>
                )}

                {/* Welcome */}
                <section className="rounded-3xl bg-slate-950 p-7 text-white sm:p-10">
                    <p className="text-sm font-semibold uppercase tracking-widest text-teal-400">
                        Student Wellness Dashboard
                    </p>

                    <h1 className="mt-4 text-3xl font-bold sm:text-4xl">
                        Welcome{user?.full_name ? `, ${user.full_name}` : " back"}!
                    </h1>

                    <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-300">
                        Take a moment to check in with yourself. Review your
                        self-reported wellbeing assessments and observe how your
                        scores change over time.
                    </p>

                    {user && (
                        <div className="mt-5 flex flex-wrap items-center gap-2 text-sm text-slate-300">
                            <ShieldCheck size={17} className="text-teal-400" />
                            <span>{user.email}</span>
                        </div>
                    )}
                </section>

                {/* Summary cards */}
                <section className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                    <SummaryCard
                        icon={<ClipboardCheck size={23} />}
                        iconClass="bg-blue-50 text-blue-700"
                        caption="All records"
                        title="Total Assessments"
                        value={String(totalAssessments)}
                        description="All assessment records reported by the server"
                    />

                    <SummaryCard
                        icon={<CheckCircle2 size={23} />}
                        iconClass="bg-emerald-50 text-emerald-700"
                        caption="Current page"
                        title="Completed on This Page"
                        value={historyLoading ? "—" : String(completedOnCurrentPage)}
                        description={`Completed records on this page of ${PAGE_SIZE}`}
                    />

                    <SummaryCard
                        icon={<Activity size={23} />}
                        iconClass="bg-teal-50 text-teal-700"
                        caption="WHO-5"
                        title="Latest Completed Score"
                        value={
                            latestCompleted?.total_score !== null &&
                                latestCompleted
                                ? `${latestCompleted.total_score} / 25`
                                : "—"
                        }
                        description={
                            latestPercentage !== null
                                ? `${latestPercentage}% of the maximum score`
                                : "Complete an assessment to see your score."
                        }
                    />
                </section>

                {/* Main actions */}
                <section className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                            <ClipboardCheck size={24} />
                        </div>

                        <h2 className="mt-5 text-xl font-bold text-slate-950">
                            Wellbeing Assessment
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-600">
                            Answer five questions about how you have been feeling over
                            the past two weeks. Review your self-reported WHO-5 score
                            when you complete the assessment.
                        </p>

                        <button
                            onClick={() => router.push("/assessment")}
                            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-3 text-sm font-bold text-white transition hover:bg-teal-800"
                        >
                            Start New Assessment
                            <ArrowRight size={17} />
                        </button>
                    </article>

                    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                            <HeartPulse size={24} />
                        </div>

                        <h2 className="mt-5 text-xl font-bold text-slate-950">
                            Your Wellbeing Matters
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-600">
                            Use your results as a tool for self-reflection. The WHO-5
                            score is informational and does not provide a medical
                            diagnosis.
                        </p>

                        {latestCompleted && (
                            <div className="mt-5 rounded-xl bg-slate-50 p-4">
                                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                                    Latest completed assessment
                                </p>
                                <p className="mt-2 text-sm font-semibold text-slate-800">
                                    {formatDate(getAssessmentDate(latestCompleted))}
                                </p>
                            </div>
                        )}
                    </article>

                    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-violet-50 text-violet-700">
                            <ScanFace size={24} />
                        </div>

                        <h2 className="mt-5 text-xl font-bold text-slate-950">
                            Face &amp; Voice Analysis
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-600">
                            Explore facial movement signals and voice-pattern predictions
                            using your camera and microphone. Results are informational
                            and are not a mental health diagnosis.
                        </p>

                        <button
                            onClick={() => router.push("/emotion")}
                            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-violet-700 px-5 py-3 text-sm font-bold text-white transition hover:bg-violet-800"
                        >
                            Open Emotion Analysis
                            <ArrowRight size={17} />
                        </button>
                    </article>
                </section>

                {/* Latest vs Previous Assessment Comparison */}
                <section className="mt-8 grid gap-6 md:grid-cols-2"></section>
                <section className="mb-7 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                    <div className="mb-5 flex items-center gap-3">
                        <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
                            <Activity className="h-5 w-5" />
                        </div>

                        <div>
                            <h2 className="text-lg font-bold text-slate-900">
                                Score Comparison
                            </h2>
                            <p className="text-sm text-slate-500">
                                Compare your two most recent completed WHO-5 assessments.
                            </p>
                        </div>
                    </div>

                    {latestScore === null || previousScore === null ? (
                        <div className="rounded-xl bg-slate-50 p-5 text-sm text-slate-600">
                            Complete at least two assessments to compare your scores.
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                            <div className="rounded-xl border border-slate-200 p-4">
                                <p className="text-sm text-slate-500">Latest Score</p>
                                <p className="mt-2 text-3xl font-bold text-slate-900">
                                    {latestScore}
                                    <span className="text-base font-medium text-slate-500">
                                        {" "}/ 25
                                    </span>
                                </p>
                            </div>

                            <div className="rounded-xl border border-slate-200 p-4">
                                <p className="text-sm text-slate-500">Previous Score</p>
                                <p className="mt-2 text-3xl font-bold text-slate-900">
                                    {previousScore}
                                    <span className="text-base font-medium text-slate-500">
                                        {" "}/ 25
                                    </span>
                                </p>
                            </div>

                            <div className="rounded-xl border border-slate-200 p-4">
                                <p className="text-sm text-slate-500">Score Difference</p>

                                <p
                                    className={`mt-2 text-3xl font-bold ${scoreComparison === "improved"
                                        ? "text-emerald-600"
                                        : scoreComparison === "declined"
                                            ? "text-rose-600"
                                            : "text-slate-900"
                                        }`}
                                >
                                    {scoreDifference !== null && scoreDifference > 0 ? "+" : ""}
                                    {scoreDifference ?? "—"}
                                    {scoreDifference !== null && (
                                        <span className="ml-2 text-base font-medium">points</span>
                                    )}
                                </p>

                                <p className="mt-2 text-sm font-medium text-slate-600">
                                    {scoreComparison === "improved"
                                        ? "Higher than your previous score"
                                        : scoreComparison === "declined"
                                            ? "Lower than your previous score"
                                            : scoreComparison === "unchanged"
                                                ? "Same as your previous score"
                                                : "Comparison unavailable"}
                                </p>
                            </div>
                        </div>
                    )}

                    <p className="mt-4 text-xs leading-5 text-slate-500">
                        WHO-5 scores reflect self-reported wellbeing. Changes in score are
                        for personal reflection and do not establish a medical diagnosis.
                    </p>
                </section>

                {/* Wellbeing trend */}
                <section className="mt-10 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
                    <div className="flex items-start gap-3">
                        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                            <TrendingUp size={23} />
                        </div>

                        <div>
                            <h2 className="text-xl font-bold text-slate-950">
                                Wellbeing Trend
                            </h2>
                            <p className="mt-1 text-sm leading-6 text-slate-600">
                                Compare your completed WHO-5 scores over time.
                            </p>
                        </div>
                    </div>

                    {trendError ? (
                        <div className="mt-6 rounded-xl bg-amber-50 p-4 text-sm text-amber-800">
                            {trendError}
                        </div>
                    ) : trendData.length === 0 ? (
                        <div className="mt-6 flex min-h-64 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 px-5 text-center">
                            <BarChart3 size={34} className="text-slate-400" />
                            <h3 className="mt-3 font-semibold text-slate-800">
                                Your trend will appear here
                            </h3>
                            <p className="mt-2 max-w-md text-sm leading-6 text-slate-500">
                                Complete a wellbeing assessment to start tracking your
                                scores. The chart uses up to the latest 100 assessment
                                records.
                            </p>
                            <button
                                onClick={() => router.push("/assessment")}
                                className="mt-4 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-800"
                            >
                                Take an Assessment
                            </button>
                        </div>
                    ) : (
                        <>
                            <div className="mt-8 h-72 w-full sm:h-80">
                                <ResponsiveContainer width="100%" height="100%">
                                    <LineChart
                                        data={trendData}
                                        margin={{
                                            top: 12,
                                            right: 18,
                                            left: -12,
                                            bottom: 8,
                                        }}
                                    >
                                        <CartesianGrid
                                            strokeDasharray="4 4"
                                            stroke="#e2e8f0"
                                        />

                                        <XAxis
                                            dataKey="label"
                                            tick={{ fontSize: 11, fill: "#64748b" }}
                                            tickLine={false}
                                            axisLine={{ stroke: "#cbd5e1" }}
                                            minTickGap={20}
                                        />

                                        <YAxis
                                            domain={[0, 25]}
                                            ticks={[0, 5, 10, 15, 20, 25]}
                                            tick={{ fontSize: 11, fill: "#64748b" }}
                                            tickLine={false}
                                            axisLine={false}
                                        />

                                        <Tooltip
                                            contentStyle={{
                                                borderRadius: 12,
                                                border: "1px solid #e2e8f0",
                                                boxShadow:
                                                    "0 4px 16px rgba(15, 23, 42, 0.08)",
                                            }}
                                            labelStyle={{
                                                color: "#0f172a",
                                                fontWeight: 600,
                                            }}
                                            formatter={(value) => [
                                                `${value ?? "—"} / 25`,
                                                "WHO-5 score",
                                            ]}
                                        />

                                        <Line
                                            type="monotone"
                                            dataKey="score"
                                            name="WHO-5 score"
                                            stroke="#0f766e"
                                            strokeWidth={3}
                                            dot={{
                                                r: 5,
                                                fill: "#0f766e",
                                                strokeWidth: 2,
                                                stroke: "#ffffff",
                                            }}
                                            activeDot={{ r: 7 }}
                                            connectNulls={false}
                                        />
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>

                            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                                <p className="text-xs leading-5 text-slate-500">
                                    {trendData.length} completed assessment
                                    {trendData.length === 1 ? "" : "s"} with valid scores
                                    in the latest {TREND_LIMIT} records. Raw score scale:
                                    0–25.
                                </p>

                                <p className="text-xs text-slate-500">
                                    Higher scores indicate better self-reported wellbeing.
                                </p>
                            </div>
                        </>
                    )}
                </section>

                {/* Persisted face and voice analysis results */}
                <section className="mt-10 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                            <p className="text-sm font-semibold uppercase tracking-widest text-violet-700">AI analysis records</p>
                            <h2 className="mt-2 text-2xl font-bold text-slate-950">Face &amp; Voice Results</h2>
                            <p className="mt-2 text-sm text-slate-600">Your latest saved facial movement averages and voice-pattern predictions.</p>
                        </div>
                        <button onClick={() => router.push("/emotion")} className="inline-flex items-center gap-2 rounded-xl bg-violet-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-violet-800">New Analysis <ArrowRight size={16} /></button>
                    </div>

                    {emotionError && <p role="alert" className="mt-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{emotionError}</p>}

                    <div className="mt-6 grid gap-5 md:grid-cols-2">
                        <article className="rounded-xl border border-teal-100 bg-teal-50/60 p-5">
                            <div className="flex items-center justify-between gap-2"><h3 className="font-semibold text-teal-950">Facial movement averages</h3><ScanFace size={20} className="text-teal-700" /></div>
                            {emotionResults.facial?.result_data.signals ? <>
                                <p className="mt-1 text-xs text-teal-800">Saved {formatDate(emotionResults.facial.created_at)}</p>
                                <div className="mt-4 space-y-3">
                                    {Object.entries(emotionResults.facial.result_data.signals).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([name, score]) => (
                                        <div key={name}><div className="mb-1 flex justify-between gap-2 text-sm"><span className="text-teal-900">{name.replace(/([A-Z])/g, " $1").replace(/^./, c => c.toUpperCase())}</span><strong className="text-teal-950">{Math.round(score * 100)}%</strong></div><div className="h-2 overflow-hidden rounded-full bg-white"><div className="h-full rounded-full bg-teal-600" style={{ width: `${Math.max(0, Math.min(100, score * 100))}%` }} /></div></div>
                                    ))}
                                </div>
                            </> : <p className="mt-3 text-sm text-teal-800">No facial result saved yet. Start camera analysis and stop it to save the recent average.</p>}
                        </article>

                        <article className="rounded-xl border border-sky-100 bg-sky-50/60 p-5">
                            <div className="flex items-center justify-between gap-2"><h3 className="font-semibold text-sky-950">Voice predictions</h3><Activity size={20} className="text-sky-700" /></div>
                            {emotionResults.voice?.result_data.predictions?.length ? <>
                                <p className="mt-1 text-xs text-sky-800">Saved {formatDate(emotionResults.voice.created_at)}</p>
                                <div className="mt-4 space-y-3">
                                    {emotionResults.voice.result_data.predictions.slice(0, 5).map((prediction) => (
                                        <div key={prediction.label}><div className="mb-1 flex justify-between gap-2 text-sm"><span className="capitalize text-sky-900">{prediction.label.replace(/[_-]/g, " ")}</span><strong className="text-sky-950">{Math.round(prediction.score * 100)}%</strong></div><div className="h-2 overflow-hidden rounded-full bg-white"><div className="h-full rounded-full bg-sky-600" style={{ width: `${Math.max(0, Math.min(100, prediction.score * 100))}%` }} /></div></div>
                                    ))}
                                </div>
                            </> : <p className="mt-3 text-sm text-sky-800">No voice result saved yet. Record a voice sample to save its predictions.</p>}
                        </article>
                    </div>

                    <div className="mt-6 border-t border-slate-100 pt-5">
                        <h3 className="font-semibold text-slate-900">Recent analysis history</h3>
                        {emotionHistory.length === 0 ? <p className="mt-2 text-sm text-slate-500">Your saved face and voice records will appear here.</p> : <div className="mt-3 divide-y divide-slate-100">{emotionHistory.map((item) => {
                            const headline = item.modality === "facial" ? "Facial movement analysis" : `Voice: ${item.result_data.predictions?.[0]?.label?.replace(/[_-]/g, " ") || "Prediction"}`;
                            const detail = item.modality === "facial" ? `${Object.keys(item.result_data.signals || {}).length} movement signals` : `${item.result_data.predictions?.length || 0} predictions`;
                            return <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-3"><div><p className="text-sm font-medium text-slate-800">{headline}</p><p className="text-xs text-slate-500">{detail} · {item.model_name}</p></div><span className="text-xs text-slate-500">{formatDate(item.created_at)}</span></div>;
                        })}</div>}
                    </div>
                    <p className="mt-4 text-xs leading-5 text-slate-500">Facial scores represent facial movements. Voice scores are model predictions, not confirmed emotions or a clinical assessment. Only derived scores and labels are stored; raw camera and microphone recordings are not saved.</p>
                </section>

                {/* Assessment history with pagination */}
                <section className="mt-10">
                    <div className="flex flex-wrap items-end justify-between gap-4">
                        <div>
                            <p className="text-sm font-semibold uppercase tracking-widest text-teal-700">
                                Your records
                            </p>
                            <h2 className="mt-2 text-2xl font-bold text-slate-950">
                                Assessment History
                            </h2>
                            <p className="mt-2 text-sm text-slate-600">
                                Review the status, scores and details of your previous
                                assessments.
                            </p>
                        </div>

                        <button
                            onClick={handleRefresh}
                            disabled={refreshing || historyLoading}
                            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
                        >
                            <RefreshCw
                                size={15}
                                className={
                                    refreshing || historyLoading ? "animate-spin" : ""
                                }
                            />
                            Refresh
                        </button>
                    </div>

                    {historyLoading ? (
                        <div className="mt-6 flex items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-10 text-sm text-slate-600">
                            <LoaderCircle className="h-5 w-5 animate-spin text-teal-700" />
                            Loading assessment history...
                        </div>
                    ) : historyError ? (
                        <div
                            role="alert"
                            className="mt-6 rounded-2xl border border-red-200 bg-red-50 p-6"
                        >
                            <p className="text-sm text-red-800">{historyError}</p>
                            <button
                                onClick={() => void loadDashboard(page, true)}
                                className="mt-4 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-red-800 ring-1 ring-red-200 hover:bg-red-100"
                            >
                                Try again
                            </button>
                        </div>
                    ) : assessments.length === 0 ? (
                        <div className="mt-6 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
                            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
                                <ClipboardCheck size={27} />
                            </div>
                            <h3 className="mt-4 text-lg font-bold text-slate-900">
                                No assessments yet
                            </h3>
                            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-600">
                                Your completed wellbeing assessments will appear here.
                                Start your first check-in whenever you are ready.
                            </p>
                            <button
                                onClick={() => router.push("/assessment")}
                                className="mt-5 inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-3 text-sm font-bold text-white hover:bg-teal-800"
                            >
                                Start Assessment
                                <ArrowRight size={17} />
                            </button>
                        </div>
                    ) : (
                        <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                            <div className="divide-y divide-slate-100">
                                {assessments.map((assessment) => {
                                    const completed = isCompleted(assessment);
                                    const percentage = completed
                                        ? getPercentage(assessment.total_score)
                                        : null;

                                    return (
                                        <article
                                            key={assessment.id}
                                            className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between sm:px-6"
                                        >
                                            <div className="flex items-start gap-4">
                                                <div
                                                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${completed
                                                        ? "bg-emerald-50 text-emerald-700"
                                                        : "bg-amber-50 text-amber-700"
                                                        }`}
                                                >
                                                    {completed ? (
                                                        <CheckCircle2 size={22} />
                                                    ) : (
                                                        <Clock3 size={22} />
                                                    )}
                                                </div>

                                                <div>
                                                    <h3 className="font-semibold text-slate-900">
                                                        Student Wellbeing Assessment
                                                    </h3>

                                                    <p className="mt-1 flex items-center gap-2 text-sm text-slate-500">
                                                        <CalendarDays size={15} />
                                                        {formatDate(
                                                            getAssessmentDate(assessment)
                                                        )}
                                                    </p>

                                                    <p className="mt-2 text-xs text-slate-400">
                                                        ID: {assessment.id}
                                                    </p>
                                                </div>
                                            </div>

                                            <div className="flex flex-wrap items-center gap-4 sm:justify-end">
                                                <span
                                                    className={`rounded-full px-3 py-1.5 text-xs font-semibold ${completed
                                                        ? "bg-emerald-50 text-emerald-700"
                                                        : "bg-amber-50 text-amber-700"
                                                        }`}
                                                >
                                                    {getStatusLabel(assessment.status)}
                                                </span>

                                                {completed &&
                                                    assessment.total_score !== null ? (
                                                    <div className="min-w-24 text-left sm:text-right">
                                                        <p className="text-lg font-bold text-slate-950">
                                                            {assessment.total_score}
                                                            <span className="text-sm font-medium text-slate-400">
                                                                {" "}/ 25
                                                            </span>
                                                        </p>
                                                        <p className="text-xs text-slate-500">
                                                            {percentage}% of maximum
                                                        </p>
                                                    </div>
                                                ) : (
                                                    <p className="text-sm text-slate-500">
                                                        No final score
                                                    </p>
                                                )}

                                                <button
                                                    onClick={() =>
                                                        void handleViewDetails(assessment)
                                                    }
                                                    className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800"
                                                >
                                                    View Details
                                                    <ArrowRight size={15} />
                                                </button>
                                            </div>
                                        </article>
                                    );
                                })}
                            </div>

                            {/* Pagination controls */}
                            <div className="flex flex-col gap-4 border-t border-slate-200 bg-slate-50 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
                                <p className="text-sm text-slate-600">
                                    {totalAssessments === 0
                                        ? "No records to display"
                                        : `Showing ${firstRecord}–${lastRecord} of ${totalAssessments} records`}
                                </p>

                                <div className="flex items-center justify-between gap-3 sm:justify-end">
                                    <button
                                        onClick={() => handlePageChange(page - 1)}
                                        disabled={
                                            page === 0 ||
                                            historyLoading ||
                                            totalPages === 0
                                        }
                                        className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
                                    >
                                        <ChevronLeft size={16} />
                                        Previous
                                    </button>

                                    <span className="whitespace-nowrap text-sm font-medium text-slate-600">
                                        Page {totalPages === 0 ? 0 : page + 1} of{" "}
                                        {totalPages}
                                    </span>

                                    <button
                                        onClick={() => handlePageChange(page + 1)}
                                        disabled={
                                            page >= totalPages - 1 ||
                                            historyLoading ||
                                            totalPages === 0
                                        }
                                        className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
                                    >
                                        Next
                                        <ChevronRight size={16} />
                                    </button>
                                </div>
                            </div>

                            <div className="border-t border-slate-200 bg-white px-5 py-3 sm:px-6">
                                <p className="text-xs leading-5 text-slate-500">
                                    Each page shows {PAGE_SIZE} records. WHO-5 scores
                                    reflect self-reported wellbeing and are not medical
                                    diagnoses.
                                </p>
                            </div>
                        </div>
                    )}
                </section>

                <footer className="mt-10 border-t border-slate-200 py-6">
                    <p className="text-center text-xs leading-5 text-slate-500">
                        MindLift AI supports wellbeing awareness and does not replace
                        professional mental health care.
                    </p>
                </footer>
            </div>

            {/* Assessment details modal */}
            {selectedAssessment && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
                    onMouseDown={(event) => {
                        if (event.target === event.currentTarget) {
                            handleCloseDetails();
                        }
                    }}
                >
                    <section
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="assessment-details-title"
                        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl sm:p-8"
                    >
                        <div className="flex items-start justify-between gap-4">
                            <div>
                                <p className="text-xs font-semibold uppercase tracking-widest text-teal-700">
                                    Assessment record
                                </p>
                                <h2
                                    id="assessment-details-title"
                                    className="mt-2 text-xl font-bold text-slate-950"
                                >
                                    Assessment Details
                                </h2>
                            </div>

                            <button
                                onClick={handleCloseDetails}
                                aria-label="Close assessment details"
                                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                            >
                                <X size={20} />
                            </button>
                        </div>

                        {detailLoading ? (
                            <div className="flex items-center justify-center gap-3 py-12 text-sm text-slate-600">
                                <LoaderCircle className="h-5 w-5 animate-spin text-teal-700" />
                                Loading assessment details...
                            </div>
                        ) : detailError ? (
                            <div
                                role="alert"
                                className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4"
                            >
                                <p className="text-sm text-red-700">{detailError}</p>
                                <button
                                    onClick={() =>
                                        void handleViewDetails(selectedAssessment)
                                    }
                                    className="mt-3 text-sm font-bold text-red-800 underline"
                                >
                                    Retry
                                </button>
                            </div>
                        ) : detailAssessment ? (
                            <div className="mt-6 space-y-4">
                                <div className="rounded-xl bg-slate-50 p-4">
                                    <p className="text-sm text-slate-500">
                                        Assessment type
                                    </p>
                                    <p className="mt-1 font-semibold capitalize text-slate-900">
                                        {detailAssessment.assessment_type.replace(
                                            /_/g,
                                            " "
                                        )}
                                    </p>
                                </div>

                                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                    <div className="rounded-xl border border-slate-200 p-4">
                                        <p className="text-sm text-slate-500">Status</p>
                                        <p className="mt-1 font-semibold text-slate-900">
                                            {getStatusLabel(detailAssessment.status)}
                                        </p>
                                    </div>

                                    <div className="rounded-xl border border-slate-200 p-4">
                                        <p className="text-sm text-slate-500">
                                            Completed on
                                        </p>
                                        <p className="mt-1 font-semibold text-slate-900">
                                            {formatDate(detailAssessment.completed_at)}
                                        </p>
                                    </div>
                                </div>

                                <div className="rounded-xl border border-teal-100 bg-teal-50 p-5">
                                    <p className="text-sm font-medium text-teal-900">
                                        WHO-5 raw score
                                    </p>

                                    {detailAssessment.total_score !== null ? (
                                        <>
                                            <p className="mt-2 text-3xl font-bold text-teal-900">
                                                {detailAssessment.total_score}
                                                <span className="text-base font-medium text-teal-700">
                                                    {" "}/ 25
                                                </span>
                                            </p>
                                            <p className="mt-2 text-sm text-teal-800">
                                                {getPercentage(
                                                    detailAssessment.total_score
                                                )}
                                                % of the maximum raw score
                                            </p>
                                        </>
                                    ) : (
                                        <p className="mt-2 text-sm text-teal-800">
                                            No final score is available for this assessment.
                                        </p>
                                    )}
                                </div>


                                <div className="rounded-xl border border-slate-200 p-5">
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                        <div>
                                            <h3 className="font-bold text-slate-950">
                                                Question-wise Results
                                            </h3>
                                            <p className="mt-1 text-sm text-slate-500">
                                                Your responses to the five WHO-5 questions
                                            </p>
                                        </div>

                                        <span className="rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
                                            {detailAssessment.answers.length} responses
                                        </span>
                                    </div>

                                    {detailAssessment.answers.length > 0 ? (
                                        <div className="mt-5 space-y-4">
                                            {detailAssessment.answers.map((answer, index) => (
                                                <article
                                                    key={answer.id}
                                                    className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                                                >
                                                    <div className="flex items-start gap-3">
                                                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white text-sm font-bold text-teal-800 ring-1 ring-slate-200">
                                                            {answer.question_order || index + 1}
                                                        </span>

                                                        <div className="min-w-0 flex-1">
                                                            <p className="text-sm font-semibold leading-6 text-slate-900">
                                                                {answer.question_text}
                                                            </p>

                                                            <div className="mt-3 flex items-center justify-between gap-3">
                                                                <span className="text-sm text-slate-600">
                                                                    Your score
                                                                </span>

                                                                <span className="rounded-lg bg-teal-100 px-3 py-1 text-sm font-bold text-teal-900">
                                                                    {answer.answer_score} / 5
                                                                </span>
                                                            </div>

                                                            <div
                                                                className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200"
                                                                role="progressbar"
                                                                aria-label={`Question ${answer.question_order || index + 1} score`}
                                                                aria-valuemin={0}
                                                                aria-valuemax={5}
                                                                aria-valuenow={answer.answer_score}
                                                            >
                                                                <div
                                                                    className="h-full rounded-full bg-teal-600 transition-all"
                                                                    style={{
                                                                        width: `${(answer.answer_score / 5) * 100}%`,
                                                                    }}
                                                                />
                                                            </div>

                                                            <p className="mt-2 text-xs text-slate-500">
                                                                Answered: {formatDate(answer.answered_at)}
                                                            </p>
                                                        </div>
                                                    </div>
                                                </article>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="mt-4 rounded-xl bg-slate-50 p-4 text-sm leading-6 text-slate-600">
                                            No individual responses are available for this assessment.
                                        </div>
                                    )}

                                    <p className="mt-4 text-xs leading-5 text-slate-500">
                                        Each question is scored from 0 to 5. The total WHO-5 raw score
                                        ranges from 0 to 25. These responses provide wellbeing
                                        information and are not a clinical diagnosis.
                                    </p>
                                </div>

                                <div className="rounded-xl border border-slate-200 p-4">
                                    <p className="text-sm text-slate-500">
                                        Assessment ID
                                    </p>
                                    <p className="mt-2 break-all font-mono text-xs text-slate-700">
                                        {detailAssessment.id}
                                    </p>
                                </div>

                                <div className="flex gap-3 rounded-xl bg-blue-50 p-4">
                                    <Info
                                        size={19}
                                        className="mt-0.5 shrink-0 text-blue-700"
                                    />
                                    <p className="text-sm leading-6 text-blue-900">
                                        This score reflects self-reported wellbeing. It is
                                        informational and is not a clinical diagnosis.
                                    </p>
                                </div>
                            </div>
                        ) : null}

                        <div className="mt-6 flex justify-end">
                            <button
                                onClick={handleCloseDetails}
                                className="rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800"
                            >
                                Close
                            </button>
                        </div>
                    </section>
                </div>
            )}
        </main>
    );
}

function SummaryCard({
    icon,
    iconClass,
    caption,
    title,
    value,
    description,
}: {
    icon: ReactNode;
    iconClass: string;
    caption: string;
    title: string;
    value: string;
    description: string;
}) {
    return (
        <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between gap-3">
                <div
                    className={`flex h-11 w-11 items-center justify-center rounded-xl ${iconClass}`}
                >
                    {icon}
                </div>
                <span className="text-right text-xs font-medium text-slate-500">
                    {caption}
                </span>
            </div>

            <p className="mt-5 text-sm font-medium text-slate-500">{title}</p>

            <p className="mt-1 text-3xl font-bold text-slate-950">{value}</p>

            <p className="mt-2 text-xs leading-5 text-slate-500">
                {description}
            </p>
        </article>
    );
}
