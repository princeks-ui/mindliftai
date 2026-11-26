
"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
    ApiError,
    verifyEmail,
    resendVerificationEmail,
} from "@/lib/api";

type VerificationStatus =
    | "verifying"
    | "success"
    | "error";

function VerifyEmailContent() {
    const searchParams = useSearchParams();

    const [status, setStatus] =
        useState<VerificationStatus>("verifying");

    const [message, setMessage] = useState(
        "Please wait while we verify your email address.",
    );

    const [email, setEmail] = useState("");
    const [resendMessage, setResendMessage] = useState("");
    const [resendLoading, setResendLoading] = useState(false);

    const verificationStarted = useRef(false);

    useEffect(() => {
        if (verificationStarted.current) return;

        const token = searchParams.get("token");

        if (!token) {
            setStatus("error");
            setMessage(
                "Verification token is missing. Please use the link sent to your email.",
            );
            return;
        }

        verificationStarted.current = true;

        async function verify() {
            try {
                const response = await verifyEmail(token!);

                setStatus("success");
                setMessage(response.message);
            } catch (error) {
                setStatus("error");

                setMessage(
                    error instanceof ApiError
                        ? error.message
                        : "Email verification failed. Please try again.",
                );
            }
        }

        void verify();
    }, [searchParams]);

    async function handleResend(e: React.FormEvent<HTMLFormElement>) {
        e.preventDefault();

        setResendLoading(true);
        setResendMessage("");

        try {
            const response = await resendVerificationEmail(email);

            setResendMessage(response.message);
            setEmail("");
        } catch (error) {
            setResendMessage(
                error instanceof ApiError
                    ? error.message
                    : "Unable to process your request. Please try again.",
            );
        } finally {
            setResendLoading(false);
        }
    }

    return (
        <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-10 text-white">
            <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-2xl">

                <div className="mb-8 text-center">
                    <div className="mb-4 text-4xl">🧠</div>

                    <h1 className="text-2xl font-bold">
                        MindLift AI
                    </h1>

                    <p className="mt-2 text-sm text-slate-400">
                        Student Mental Wellness Platform
                    </p>
                </div>

                {status === "verifying" && (
                    <div className="py-6 text-center">
                        <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-4 border-slate-700 border-t-blue-500" />

                        <h2 className="text-xl font-semibold">
                            Verifying your email
                        </h2>

                        <p className="mt-3 text-sm text-slate-400">
                            {message}
                        </p>
                    </div>
                )}

                {status === "success" && (
                    <div className="py-6 text-center">
                        <div className="mb-5 text-5xl">✓</div>

                        <h2 className="text-xl font-semibold text-green-400">
                            Email Verified Successfully!
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-300">
                            {message}
                        </p>

                        <a
                            href="/login"
                            className="mt-8 block rounded-lg bg-blue-600 px-5 py-3 font-semibold transition hover:bg-blue-700"
                        >
                            Continue to Login
                        </a>
                    </div>
                )}

                {status === "error" && (
                    <div className="py-5 text-center">
                        <div className="mb-5 text-5xl">!</div>

                        <h2 className="text-xl font-semibold text-red-400">
                            Verification Failed
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-300">
                            {message}
                        </p>

                        <div className="mt-8 border-t border-slate-700 pt-6 text-left">
                            <h3 className="mb-3 font-semibold">
                                Request a new verification link
                            </h3>

                            <form onSubmit={handleResend}>
                                <label
                                    htmlFor="email"
                                    className="mb-2 block text-sm text-slate-300"
                                >
                                    Email address
                                </label>

                                <input
                                    id="email"
                                    type="email"
                                    required
                                    maxLength={320}
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="Enter your registered email"
                                    className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 text-white outline-none focus:border-blue-500"
                                />

                                <button
                                    type="submit"
                                    disabled={resendLoading}
                                    className="mt-4 w-full rounded-lg bg-blue-600 px-5 py-3 font-semibold transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                    {resendLoading
                                        ? "Sending..."
                                        : "Resend Verification Email"}
                                </button>

                                {resendMessage && (
                                    <p
                                        role="status"
                                        className="mt-4 text-sm text-slate-300"
                                    >
                                        {resendMessage}
                                    </p>
                                )}
                            </form>
                        </div>
                    </div>
                )}
            </div>
        </main>
    );
}

export default function VerifyEmailPage() {
    return (
        <Suspense
            fallback={
                <main className="flex min-h-screen items-center justify-center bg-slate-950 text-white">
                    Loading verification page...
                </main>
            }
        >
            <VerifyEmailContent />
        </Suspense>
    );
}
