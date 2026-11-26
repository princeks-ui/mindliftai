
"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import {
    ArrowLeft,
    ArrowRight,
    CheckCircle2,
    Eye,
    EyeOff,
    HeartPulse,
    LockKeyhole,
    Mail,
    ShieldCheck,
    UserRound,
} from "lucide-react";

import {
    ApiError,
    apiRequest,
    resendVerificationEmail,
} from "@/lib/api";

type RegistrationResponse = {
    id: string;
    email: string;
    full_name: string;
    role: string;
    is_active: boolean;
    is_verified: boolean;
};

export default function RegisterPage() {
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);

    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [consent, setConsent] = useState(false);

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const [registrationComplete, setRegistrationComplete] = useState(false);
    const [emailDeliveryIssue, setEmailDeliveryIssue] = useState(false);

    const [resendLoading, setResendLoading] = useState(false);
    const [resendMessage, setResendMessage] = useState("");

    const passwordRequirements = [
        {
            label: "At least 8 characters",
            valid: password.length >= 8,
        },
        {
            label: "One uppercase letter",
            valid: /[A-Z]/.test(password),
        },
        {
            label: "One lowercase letter",
            valid: /[a-z]/.test(password),
        },
        {
            label: "One number",
            valid: /\d/.test(password),
        },
        {
            label: "One special character",
            valid: /[^a-zA-Z0-9]/.test(password),
        },
    ];

    const passwordValid = passwordRequirements.every(
        (requirement) => requirement.valid,
    );

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();

        setError("");
        setResendMessage("");

        if (password !== confirmPassword) {
            setError("Passwords do not match.");
            return;
        }

        if (!passwordValid) {
            setError("Please satisfy all password requirements.");
            return;
        }

        if (!consent) {
            setError("Please accept the consent statement to continue.");
            return;
        }

        setLoading(true);

        try {
            await apiRequest<RegistrationResponse>("/auth/register", {
                method: "POST",
                body: {
                    full_name: fullName.trim(),
                    email: email.trim(),
                    password,
                    consent_accepted: consent,
                },
            });

            setRegistrationComplete(true);
            setEmailDeliveryIssue(false);
        } catch (err) {
            if (err instanceof ApiError && err.status === 503) {
                // Backend creates the account before attempting email delivery.
                setRegistrationComplete(true);
                setEmailDeliveryIssue(true);
            } else {
                setError(
                    err instanceof Error
                        ? err.message
                        : "Registration failed. Please try again.",
                );
            }
        } finally {
            setLoading(false);
        }
    };

    const handleResend = async () => {
        setResendLoading(true);
        setResendMessage("");

        try {
            const response = await resendVerificationEmail(email.trim());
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
                    <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(20,184,166,0.22),transparent_35%),radial-gradient(circle_at_bottom_left,rgba(37,99,235,0.18),transparent_35%)]" />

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
                                Create your account
                            </p>

                            <h1 className="mt-5 text-4xl font-bold leading-tight text-white xl:text-5xl">
                                Start your
                                <span className="block text-teal-400">
                                    MindLift journey.
                                </span>
                            </h1>

                            <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">
                                Create a secure student account to access assessments,
                                wellbeing insights, support resources and the MindLift AI
                                companion.
                            </p>

                            <div className="mt-8 space-y-4">
                                {[
                                    "Personalized wellbeing experience",
                                    "Secure role-based access",
                                    "Optional AI-powered analysis",
                                    "Human support pathways",
                                ].map((item) => (
                                    <div
                                        key={item}
                                        className="flex items-center gap-3 text-sm text-slate-300"
                                    >
                                        <CheckCircle2 size={18} className="text-teal-400" />
                                        {item}
                                    </div>
                                ))}
                            </div>
                        </div>

                        <p className="text-xs leading-5 text-slate-500">
                            MindLift AI is designed for wellbeing screening and support.
                            It does not provide medical diagnosis.
                        </p>
                    </div>
                </section>

                {/* Registration panel */}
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

                            {registrationComplete ? (
                                /* Registration success */
                                <div className="py-5 text-center">
                                    <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-full bg-teal-50">
                                        <Mail size={30} className="text-teal-700" />
                                    </div>

                                    <h2 className="text-2xl font-bold tracking-tight text-slate-950">
                                        {emailDeliveryIssue
                                            ? "Account Created"
                                            : "Verify Your Email"}
                                    </h2>

                                    <p className="mt-4 text-sm leading-6 text-slate-600">
                                        {emailDeliveryIssue
                                            ? "Your account has been created, but we could not send the verification email."
                                            : "Your account has been created successfully. Please check your inbox and verify your email address before logging in."}
                                    </p>

                                    <div className="mt-5 rounded-xl border border-teal-100 bg-teal-50 p-4">
                                        <p className="text-xs font-medium text-teal-800">
                                            Verification email address
                                        </p>
                                        <p className="mt-1 break-all text-sm font-bold text-teal-950">
                                            {email}
                                        </p>
                                    </div>

                                    <div className="mt-6 space-y-3">
                                        <button
                                            type="button"
                                            onClick={handleResend}
                                            disabled={resendLoading}
                                            className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3.5 text-sm font-bold text-white transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
                                        >
                                            {resendLoading
                                                ? "Sending..."
                                                : "Resend Verification Email"}
                                        </button>

                                        {resendMessage && (
                                            <p
                                                role="status"
                                                className="text-sm leading-5 text-slate-600"
                                            >
                                                {resendMessage}
                                            </p>
                                        )}

                                        <Link
                                            href="/login"
                                            className="flex w-full items-center justify-center rounded-xl border border-slate-200 px-5 py-3.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                                        >
                                            Continue to Login
                                        </Link>
                                    </div>

                                    <p className="mt-6 text-xs leading-5 text-slate-400">
                                        Check your spam or junk folder if the email does not
                                        appear in your inbox.
                                    </p>
                                </div>
                            ) : (
                                <>
                                    <div>
                                        <h2 className="text-2xl font-bold tracking-tight text-slate-950">
                                            Create your account
                                        </h2>

                                        <p className="mt-2 text-sm leading-6 text-slate-500">
                                            Set up your secure MindLift student account.
                                        </p>
                                    </div>

                                    <form
                                        onSubmit={handleSubmit}
                                        className="mt-7 space-y-5"
                                    >
                                        {/* Full name */}
                                        <div>
                                            <label
                                                htmlFor="fullName"
                                                className="mb-2 block text-sm font-semibold text-slate-700"
                                            >
                                                Full name
                                            </label>

                                            <div className="relative">
                                                <UserRound
                                                    size={18}
                                                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                                                />

                                                <input
                                                    id="fullName"
                                                    name="fullName"
                                                    type="text"
                                                    autoComplete="name"
                                                    placeholder="Enter your full name"
                                                    value={fullName}
                                                    onChange={(event) =>
                                                        setFullName(event.target.value)
                                                    }
                                                    required
                                                    minLength={2}
                                                    maxLength={100}
                                                    disabled={loading}
                                                    className="mindlift-input !pl-12 !pr-4"
                                                />
                                            </div>
                                        </div>

                                        {/* Email */}
                                        <div>
                                            <label
                                                htmlFor="email"
                                                className="mb-2 block text-sm font-semibold text-slate-700"
                                            >
                                                University email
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
                                                    placeholder="you@university.edu"
                                                    value={email}
                                                    onChange={(event) =>
                                                        setEmail(event.target.value)
                                                    }
                                                    required
                                                    maxLength={320}
                                                    disabled={loading}
                                                    className="mindlift-input !pl-12 !pr-4"
                                                />
                                            </div>
                                        </div>

                                        {/* Password */}
                                        <div>
                                            <label
                                                htmlFor="password"
                                                className="mb-2 block text-sm font-semibold text-slate-700"
                                            >
                                                Password
                                            </label>

                                            <div className="relative">
                                                <LockKeyhole
                                                    size={18}
                                                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                                                />

                                                <input
                                                    id="password"
                                                    name="password"
                                                    type={showPassword ? "text" : "password"}
                                                    autoComplete="new-password"
                                                    placeholder="Create a strong password"
                                                    value={password}
                                                    onChange={(event) =>
                                                        setPassword(event.target.value)
                                                    }
                                                    required
                                                    minLength={8}
                                                    maxLength={128}
                                                    disabled={loading}
                                                    className="mindlift-input !pl-12 !pr-12"
                                                />

                                                <button
                                                    type="button"
                                                    onClick={() =>
                                                        setShowPassword((value) => !value)
                                                    }
                                                    aria-label={
                                                        showPassword ? "Hide password" : "Show password"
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

                                            <div className="mt-3 space-y-1.5">
                                                {passwordRequirements.map((requirement) => (
                                                    <div
                                                        key={requirement.label}
                                                        className={`flex items-center gap-2 text-xs ${requirement.valid
                                                            ? "text-green-600"
                                                            : "text-slate-400"
                                                            }`}
                                                    >
                                                        <CheckCircle2 size={14} />
                                                        {requirement.label}
                                                    </div>
                                                ))}
                                            </div>
                                        </div>

                                        {/* Confirm password */}
                                        <div>
                                            <label
                                                htmlFor="confirmPassword"
                                                className="mb-2 block text-sm font-semibold text-slate-700"
                                            >
                                                Confirm password
                                            </label>

                                            <div className="relative">
                                                <LockKeyhole
                                                    size={18}
                                                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                                                />

                                                <input
                                                    id="confirmPassword"
                                                    name="confirmPassword"
                                                    type={
                                                        showConfirmPassword ? "text" : "password"
                                                    }
                                                    autoComplete="new-password"
                                                    placeholder="Re-enter your password"
                                                    value={confirmPassword}
                                                    onChange={(event) =>
                                                        setConfirmPassword(event.target.value)
                                                    }
                                                    required
                                                    minLength={8}
                                                    maxLength={128}
                                                    disabled={loading}
                                                    className="mindlift-input !pl-12 !pr-12"
                                                />

                                                <button
                                                    type="button"
                                                    onClick={() =>
                                                        setShowConfirmPassword((value) => !value)
                                                    }
                                                    aria-label={
                                                        showConfirmPassword
                                                            ? "Hide confirm password"
                                                            : "Show confirm password"
                                                    }
                                                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 transition hover:text-slate-700"
                                                >
                                                    {showConfirmPassword ? (
                                                        <EyeOff size={18} />
                                                    ) : (
                                                        <Eye size={18} />
                                                    )}
                                                </button>
                                            </div>

                                            {confirmPassword.length > 0 &&
                                                password !== confirmPassword && (
                                                    <p className="mt-2 text-xs font-medium text-red-600">
                                                        Passwords do not match.
                                                    </p>
                                                )}
                                        </div>

                                        {/* Consent */}
                                        <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                                            <input
                                                type="checkbox"
                                                checked={consent}
                                                onChange={(event) =>
                                                    setConsent(event.target.checked)
                                                }
                                                required
                                                disabled={loading}
                                                className="mt-0.5 h-4 w-4 shrink-0 rounded border-slate-300 accent-teal-700"
                                            />

                                            <span className="text-xs leading-5 text-slate-600">
                                                I understand that MindLift provides wellbeing
                                                screening and support, and I consent to creating
                                                an account and using the platform according to
                                                its privacy and consent policies.
                                            </span>
                                        </label>

                                        {/* API error */}
                                        {error && (
                                            <div
                                                role="alert"
                                                className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm leading-5 text-red-700"
                                            >
                                                {error}
                                            </div>
                                        )}

                                        {/* Submit */}
                                        <button
                                            type="submit"
                                            disabled={
                                                loading ||
                                                !consent ||
                                                !passwordValid ||
                                                password !== confirmPassword
                                            }
                                            className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3.5 text-sm font-bold text-white shadow-lg shadow-teal-700/15 transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:shadow-none"
                                        >
                                            {loading ? "Creating Account..." : "Create Account"}

                                            {!loading && <ArrowRight size={18} />}
                                        </button>
                                    </form>

                                    <div className="mt-7 flex items-center gap-4">
                                        <div className="h-px flex-1 bg-slate-200" />
                                        <span className="text-xs text-slate-400">OR</span>
                                        <div className="h-px flex-1 bg-slate-200" />
                                    </div>

                                    <p className="mt-6 text-center text-sm text-slate-500">
                                        Already have an account?{" "}
                                        <Link
                                            href="/login"
                                            className="font-bold text-teal-700 hover:text-teal-800"
                                        >
                                            Sign in
                                        </Link>
                                    </p>
                                </>
                            )}
                        </div>

                        <div className="mt-6 flex items-start gap-2 text-xs leading-5 text-slate-400">
                            <ShieldCheck size={15} className="mt-0.5 shrink-0" />

                            <p>
                                Sensitive features such as voice and camera analysis
                                will require separate consent before activation.
                            </p>
                        </div>
                    </div>
                </section>
            </div>
        </main>
    );
}
