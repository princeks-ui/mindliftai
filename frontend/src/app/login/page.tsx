
"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import {
    ArrowLeft,
    ArrowRight,
    Eye,
    EyeOff,
    HeartPulse,
    LockKeyhole,
    Mail,
    ShieldCheck,
} from "lucide-react";

import {
    ApiError,
    apiRequest,
    resendVerificationEmail,
} from "@/lib/api";

interface LoginResponse {
    access_token: string;
    token_type?: string;
}

const EMAIL_NOT_VERIFIED =
    "Email not verified. Please verify your email before logging in.";

export default function LoginPage() {
    const router = useRouter();

    const [showPassword, setShowPassword] = useState(false);
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    const [error, setError] = useState("");
    const [isLoading, setIsLoading] = useState(false);

    const [requiresVerification, setRequiresVerification] =
        useState(false);

    const [resendLoading, setResendLoading] = useState(false);
    const [resendMessage, setResendMessage] = useState("");

    const handleSubmit = async (
        event: FormEvent<HTMLFormElement>,
    ) => {
        event.preventDefault();

        setError("");
        setResendMessage("");
        setRequiresVerification(false);

        const normalizedEmail = email.trim().toLowerCase();

        if (!normalizedEmail || !password) {
            setError("Please enter your email and password.");
            return;
        }

        setIsLoading(true);

        try {
            const loginData = await apiRequest<LoginResponse>(
                "/auth/login",
                {
                    method: "POST",
                    body: {
                        email: normalizedEmail,
                        password,
                    },
                },
            );

            if (!loginData.access_token) {
                setError(
                    "The server did not return an access token. Please try again.",
                );
                return;
            }

            /*
             * Temporary authentication storage.
             * For production, prefer a backend-managed HttpOnly,
             * Secure and SameSite cookie architecture.
             */
            sessionStorage.setItem(
                "mindlift_access_token",
                loginData.access_token,
            );

            router.replace("/dashboard");
        } catch (err) {
            if (err instanceof ApiError) {
                if (
                    err.status === 403 &&
                    err.message === EMAIL_NOT_VERIFIED
                ) {
                    setError(EMAIL_NOT_VERIFIED);
                    setRequiresVerification(true);
                } else {
                    setError(err.message);
                }
            } else {
                setError(
                    "Unable to connect to the server. Make sure the MindLift AI backend is running.",
                );
            }
        } finally {
            setIsLoading(false);
        }
    };

    const handleResendVerification = async () => {
        const normalizedEmail = email.trim().toLowerCase();

        if (!normalizedEmail) {
            setResendMessage("Please enter your email address.");
            return;
        }

        setResendLoading(true);
        setResendMessage("");

        try {
            const response = await resendVerificationEmail(
                normalizedEmail,
            );

            setResendMessage(response.message);
        } catch (err) {
            setResendMessage(
                err instanceof Error
                    ? err.message
                    : "Unable to process your request. Please try again.",
            );
        } finally {
            setResendLoading(false);
        }
    };

    return (
        <main className="min-h-screen bg-slate-50">
            <div className="grid min-h-screen lg:grid-cols-2">

                {/* Left panel */}
                <section className="relative hidden overflow-hidden bg-slate-950 lg:flex">
                    <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(20,184,166,0.22),transparent_35%),radial-gradient(circle_at_bottom_right,rgba(37,99,235,0.18),transparent_35%)]" />

                    <div className="relative flex w-full flex-col justify-between p-10 xl:p-14">
                        <Link
                            href="/"
                            className="flex w-fit items-center gap-3 text-white"
                        >
                            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-600">
                                <HeartPulse size={23} />
                            </div>

                            <div>
                                <p className="text-lg font-bold">
                                    MindLift <span className="text-teal-400">AI</span>
                                </p>
                                <p className="text-[10px] uppercase tracking-[0.18em] text-slate-400">
                                    Student Wellness
                                </p>
                            </div>
                        </Link>

                        <div className="max-w-xl">
                            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-teal-400">
                                Welcome back
                            </p>

                            <h1 className="mt-5 text-4xl font-bold leading-tight text-white xl:text-5xl">
                                Your wellbeing journey,
                                <span className="block text-teal-400">
                                    all in one place.
                                </span>
                            </h1>

                            <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">
                                Access your personal wellbeing dashboard, assessments,
                                support resources and MindLift AI companion.
                            </p>

                            <div className="mt-8 space-y-4">
                                {[
                                    "Personal wellbeing tracking",
                                    "AI-assisted support",
                                    "Privacy-conscious platform",
                                ].map((item) => (
                                    <div
                                        key={item}
                                        className="flex items-center gap-3 text-sm text-slate-300"
                                    >
                                        <ShieldCheck
                                            size={18}
                                            className="text-teal-400"
                                        />
                                        {item}
                                    </div>
                                ))}
                            </div>
                        </div>

                        <p className="text-xs text-slate-500">
                            MindLift AI is a screening and support platform, not a
                            medical diagnostic system.
                        </p>
                    </div>
                </section>

                {/* Login panel */}
                <section className="flex min-h-screen items-center justify-center px-5 py-10 sm:px-8">
                    <div className="w-full max-w-md">

                        <Link
                            href="/"
                            className="mb-8 inline-flex items-center gap-2 text-sm font-medium text-slate-500 transition hover:text-teal-700 lg:hidden"
                        >
                            <ArrowLeft size={16} />
                            Back to home
                        </Link>

                        <div className="mb-8 lg:hidden">
                            <div className="flex items-center gap-3">
                                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-white">
                                    <HeartPulse size={21} />
                                </div>

                                <div>
                                    <p className="font-bold text-slate-950">
                                        MindLift <span className="text-teal-700">AI</span>
                                    </p>
                                    <p className="text-[10px] uppercase tracking-[0.16em] text-slate-500">
                                        Student Wellness
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-xl shadow-slate-900/5 sm:p-8">

                            <div>
                                <h2 className="text-2xl font-bold tracking-tight text-slate-950">
                                    Sign in to MindLift
                                </h2>

                                <p className="mt-2 text-sm leading-6 text-slate-500">
                                    Continue your personal wellbeing journey.
                                </p>
                            </div>

                            <form
                                onSubmit={handleSubmit}
                                className="mt-8 space-y-5"
                            >
                                {/* Email */}
                                <div>
                                    <label
                                        htmlFor="email"
                                        className="mb-2 block text-sm font-semibold text-slate-700"
                                    >
                                        Email address
                                    </label>

                                    <div className="relative">
                                        <Mail
                                            size={18}
                                            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                                        />

                                        <input
                                            id="email"
                                            name="email"
                                            type="email"
                                            autoComplete="email"
                                            placeholder="you@example.com"
                                            value={email}
                                            onChange={(event) => {
                                                setEmail(event.target.value);
                                                setRequiresVerification(false);
                                                setError("");
                                                setResendMessage("");
                                            }}
                                            required
                                            disabled={isLoading}
                                            className="mindlift-input !pl-12 !pr-4"
                                        />
                                    </div>
                                </div>

                                {/* Password */}
                                <div>
                                    <div className="mb-2 flex items-center justify-between">
                                        <label
                                            htmlFor="password"
                                            className="block text-sm font-semibold text-slate-700"
                                        >
                                            Password
                                        </label>

                                        <Link
                                            href="/forgot-password"
                                            className="text-xs font-semibold text-teal-700 hover:text-teal-800"
                                        >
                                            Forgot password?
                                        </Link>
                                    </div>

                                    <div className="relative">
                                        <LockKeyhole
                                            size={18}
                                            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                                        />

                                        <input
                                            id="password"
                                            name="password"
                                            type={showPassword ? "text" : "password"}
                                            autoComplete="current-password"
                                            placeholder="Enter your password"
                                            value={password}
                                            onChange={(event) => {
                                                setPassword(event.target.value);
                                                setError("");
                                                setRequiresVerification(false);
                                                setResendMessage("");
                                            }}
                                            required
                                            disabled={isLoading}
                                            className="mindlift-input !pl-12 !pr-12"
                                        />

                                        <button
                                            type="button"
                                            onClick={() =>
                                                setShowPassword((value) => !value)
                                            }
                                            aria-label={
                                                showPassword
                                                    ? "Hide password"
                                                    : "Show password"
                                            }
                                            className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 transition hover:text-slate-700"
                                        >
                                            {showPassword ? (
                                                <EyeOff size={18} />
                                            ) : (
                                                <Eye size={18} />
                                            )}
                                        </button>
                                    </div>
                                </div>

                                {/* API error */}
                                {error && (
                                    <div
                                        role="alert"
                                        aria-live="polite"
                                        className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm leading-5 text-red-700"
                                    >
                                        {error}
                                    </div>
                                )}

                                {/* Email verification resend */}
                                {requiresVerification && (
                                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
                                        <div className="flex items-start gap-2">
                                            <Mail
                                                size={18}
                                                className="mt-0.5 shrink-0 text-amber-700"
                                            />

                                            <div>
                                                <p className="text-sm font-semibold text-amber-900">
                                                    Verify your email address
                                                </p>

                                                <p className="mt-1 text-xs leading-5 text-amber-800">
                                                    You must verify your email before accessing
                                                    your MindLift account.
                                                </p>
                                            </div>
                                        </div>

                                        <button
                                            type="button"
                                            onClick={handleResendVerification}
                                            disabled={resendLoading}
                                            className="mt-4 flex w-full items-center justify-center rounded-lg bg-amber-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-800 disabled:cursor-not-allowed disabled:opacity-60"
                                        >
                                            {resendLoading
                                                ? "Sending..."
                                                : "Resend Verification Email"}
                                        </button>

                                        {resendMessage && (
                                            <p
                                                role="status"
                                                aria-live="polite"
                                                className="mt-3 text-xs leading-5 text-amber-900"
                                            >
                                                {resendMessage}
                                            </p>
                                        )}
                                    </div>
                                )}

                                {/* Remember me */}
                                <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-600">
                                    <input
                                        type="checkbox"
                                        className="h-4 w-4 rounded border-slate-300 accent-teal-700"
                                    />
                                    Remember me
                                </label>

                                {/* Submit */}
                                <button
                                    type="submit"
                                    disabled={isLoading}
                                    className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3.5 text-sm font-bold text-white shadow-lg shadow-teal-700/15 transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-60"
                                >
                                    {isLoading ? "Signing in..." : "Sign In"}

                                    {!isLoading && <ArrowRight size={18} />}
                                </button>
                            </form>

                            <div className="my-7 flex items-center gap-4">
                                <div className="h-px flex-1 bg-slate-200" />
                                <span className="text-xs text-slate-400">OR</span>
                                <div className="h-px flex-1 bg-slate-200" />
                            </div>

                            <p className="text-center text-sm text-slate-500">
                                Don&apos;t have an account?{" "}
                                <Link
                                    href="/register"
                                    className="font-bold text-teal-700 hover:text-teal-800"
                                >
                                    Create account
                                </Link>
                            </p>
                        </div>

                        <p className="mt-6 text-center text-xs leading-5 text-slate-400">
                            By continuing, you agree to use MindLift responsibly and
                            understand that automated outputs are informational
                            support indicators, not medical diagnoses.
                        </p>
                    </div>
                </section>
            </div>
        </main>
    );
}
