
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
    Camera,
    CameraOff,
    Loader2,
    ShieldCheck,
    Smile,
    AudioLines,
} from "lucide-react";

import type { FaceLandmarker } from "@mediapipe/tasks-vision";
import VoiceEmotion from "@/components/VoiceEmotion";

type ExpressionSignal = {
    name: string;
    score: number;
};

type VoicePrediction = {
    label: string;
    score: number;
};

type FacialSample = {
    timestamp: number;
    values: Record<string, number>;
};

const SIGNAL_LABELS: Record<string, string> = {
    mouthSmileLeft: "Left smile",
    mouthSmileRight: "Right smile",
    browInnerUp: "Inner brow raised",
    browDownLeft: "Left brow lowered",
    browDownRight: "Right brow lowered",
    eyeBlinkLeft: "Left eye blink",
    eyeBlinkRight: "Right eye blink",
    jawOpen: "Jaw open",
    mouthFrownLeft: "Left mouth corner lowered",
    mouthFrownRight: "Right mouth corner lowered",
};

export default function EmotionPage() {
    const videoRef = useRef<HTMLVideoElement>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const landmarkerRef = useRef<FaceLandmarker | null>(null);
    const animationRef = useRef<number | null>(null);
    const lastVideoTimeRef = useRef(-1);
    const facialHistoryRef = useRef<FacialSample[]>([]);
    const lastAverageSampleRef = useRef(0);
    const facialSavedRef = useRef(false);

    const [saveMessage, setSaveMessage] = useState("");
    const [saveError, setSaveError] = useState("");

    const [cameraOn, setCameraOn] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [faceDetected, setFaceDetected] = useState(false);
    const [signals, setSignals] = useState<ExpressionSignal[]>([]);
    const [averageSignals, setAverageSignals] = useState<ExpressionSignal[]>([]);
    const [voiceResults, setVoiceResults] = useState<VoicePrediction[]>([]);

    const handleVoiceResults = useCallback(
        (predictions: VoicePrediction[]) => {
            setVoiceResults(predictions);
            if (predictions.length === 0) return;

            const token = sessionStorage.getItem("mindlift_access_token");
            if (!token) {
                setSaveError("Login session not found. Please sign in again to save voice results.");
                return;
            }

            void fetch(`${(process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "")}/api/v1/emotion-results/voice`, {
                method: "POST",
                headers: {
                    Accept: "application/json",
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${token}`,
                },
                body: JSON.stringify({
                    predictions,
                    model_name: "Speech Emotion Classification ONNX",
                }),
            }).then(async (response) => {
                if (!response.ok) {
                    const detail = await response.json().catch(() => null);
                    throw new Error(detail?.detail || "Voice result could not be saved. Check voice-analysis consent.");
                }
                setSaveMessage("Voice result saved to your dashboard.");
                setSaveError("");
            }).catch((err: unknown) => {
                setSaveError(err instanceof Error ? err.message : "Voice result could not be saved.");
            });
        },
        []
    );

    const stopCamera = useCallback(() => {
        const samples = facialHistoryRef.current;
        if (samples.length > 0 && !facialSavedRef.current) {
            const keys = Object.keys(SIGNAL_LABELS);
            const averagedValues: Record<string, number> = {};
            for (const key of keys) {
                const total = samples.reduce((sum, sample) => sum + (sample.values[key] ?? 0), 0);
                averagedValues[key] = total / samples.length;
            }
            const token = sessionStorage.getItem("mindlift_access_token");
            if (token) {
                facialSavedRef.current = true;
                void fetch(`${(process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "")}/api/v1/emotion-results/facial`, {
                    method: "POST",
                    headers: {
                        Accept: "application/json",
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({
                        signals: averagedValues,
                        model_name: "MediaPipe Face Landmarker",
                    }),
                }).then(async (response) => {
                    if (!response.ok) {
                        const detail = await response.json().catch(() => null);
                        throw new Error(detail?.detail || "Facial result could not be saved. Check facial-analysis consent.");
                    }
                    setSaveMessage("Facial result saved to your dashboard.");
                    setSaveError("");
                }).catch((err: unknown) => {
                    setSaveError(err instanceof Error ? err.message : "Facial result could not be saved.");
                });
            } else {
                setSaveError("Login session not found. Please sign in again to save facial results.");
            }
        }
        if (animationRef.current !== null) {
            cancelAnimationFrame(animationRef.current);
            animationRef.current = null;
        }

        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        landmarkerRef.current?.close();
        landmarkerRef.current = null;

        if (videoRef.current) {
            videoRef.current.srcObject = null;
        }

        setCameraOn(false);
        setFaceDetected(false);
        setSignals([]);
        setAverageSignals([]);
        facialHistoryRef.current = [];
        lastAverageSampleRef.current = 0;
    }, []);

    const startDetection = useCallback(async () => {
        setError("");
        setLoading(true);
        facialHistoryRef.current = [];
        lastAverageSampleRef.current = 0;
        facialSavedRef.current = false;
        setAverageSignals([]);

        try {
            if (!navigator.mediaDevices?.getUserMedia) {
                throw new Error(
                    "Camera access requires HTTPS or localhost in your browser."
                );
            }

            const stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: "user",
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                },
                audio: false,
            });

            streamRef.current = stream;

            const video = videoRef.current;

            if (!video) {
                throw new Error("Video element is not available.");
            }

            video.srcObject = stream;
            await video.play();

            const { FaceLandmarker, FilesetResolver } = await import(
                "@mediapipe/tasks-vision"
            );

            const fileset = await FilesetResolver.forVisionTasks(
                "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.2.3/wasm"
            );

            const landmarker = await FaceLandmarker.createFromOptions(
                fileset,
                {
                    baseOptions: {
                        modelAssetPath:
                            "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
                        delegate: "GPU",
                    },
                    runningMode: "VIDEO",
                    numFaces: 1,
                    outputFaceBlendshapes: true,
                }
            );

            landmarkerRef.current = landmarker;
            setCameraOn(true);

            const detect = () => {
                const currentVideo = videoRef.current;
                const currentLandmarker = landmarkerRef.current;

                if (
                    !currentVideo ||
                    !currentLandmarker ||
                    currentVideo.readyState < 2
                ) {
                    animationRef.current = requestAnimationFrame(detect);
                    return;
                }

                if (currentVideo.currentTime !== lastVideoTimeRef.current) {
                    lastVideoTimeRef.current = currentVideo.currentTime;

                    const result = currentLandmarker.detectForVideo(
                        currentVideo,
                        performance.now()
                    );

                    const hasFace = result.faceLandmarks.length > 0;
                    setFaceDetected(hasFace);

                    if (hasFace && result.faceBlendshapes.length > 0) {
                        const categories =
                            result.faceBlendshapes[0].categories;

                        const relevantCategories = categories.filter(
                            (item) => item.categoryName in SIGNAL_LABELS
                        );

                        const nextSignals = relevantCategories
                            .map((item) => ({
                                name: SIGNAL_LABELS[item.categoryName],
                                score: item.score,
                            }))
                            .sort((a, b) => b.score - a.score)
                            .slice(0, 6);

                        setSignals(nextSignals);

                        // Sample the blendshapes four times per second and
                        // average the most recent 10 seconds.
                        const now = performance.now();
                        if (now - lastAverageSampleRef.current >= 250) {
                            lastAverageSampleRef.current = now;

                            const values = Object.fromEntries(
                                relevantCategories.map((item) => [
                                    item.categoryName,
                                    item.score,
                                ])
                            ) as Record<string, number>;

                            facialHistoryRef.current.push({
                                timestamp: now,
                                values,
                            });

                            const cutoff = now - 10_000;
                            facialHistoryRef.current =
                                facialHistoryRef.current.filter(
                                    (sample) => sample.timestamp >= cutoff
                                );

                            const samples = facialHistoryRef.current;
                            const averaged = Object.keys(SIGNAL_LABELS)
                                .map((key) => {
                                    const total = samples.reduce(
                                        (sum, sample) =>
                                            sum + (sample.values[key] ?? 0),
                                        0
                                    );

                                    return {
                                        name: SIGNAL_LABELS[key],
                                        score: total / samples.length,
                                    };
                                })
                                .sort((a, b) => b.score - a.score)
                                .slice(0, 6);

                            setAverageSignals(averaged);
                        }
                    } else {
                        setSignals([]);
                        setAverageSignals([]);
                        facialHistoryRef.current = [];
                        lastAverageSampleRef.current = 0;
                    }
                }

                animationRef.current = requestAnimationFrame(detect);
            };

            animationRef.current = requestAnimationFrame(detect);
        } catch (err) {
            stopCamera();

            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to start facial expression analysis."
            );
        } finally {
            setLoading(false);
        }
    }, [stopCamera]);

    useEffect(() => {
        return () => {
            if (animationRef.current !== null) {
                cancelAnimationFrame(animationRef.current);
            }

            streamRef.current?.getTracks().forEach((track) => track.stop());
            landmarkerRef.current?.close();
        };
    }, []);

    return (
        <main className="min-h-screen bg-slate-50 px-4 py-8 sm:px-6 lg:px-8 2xl:px-10">
            <div className="mx-auto w-full max-w-[1600px]">
                <header className="mb-8">
                    <div className="mb-3 flex items-center gap-2 text-teal-700">
                        <Smile size={25} />
                        <span className="text-sm font-semibold">
                            MindLift AI
                        </span>
                    </div>

                    <h1 className="text-3xl font-bold text-slate-900 sm:text-4xl xl:text-5xl">
                        Facial Expression Analysis
                    </h1>

                    <p className="mt-3 max-w-3xl text-base text-slate-600 sm:text-lg">
                        Observe facial movement signals in real time using
                        your camera.
                    </p>
                </header>

                <div className="grid gap-6 lg:grid-cols-12 lg:items-stretch">
                    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7 lg:col-span-7 2xl:p-8">
                        <div className="mb-4 flex items-center justify-between">
                            <h2 className="text-lg font-semibold text-slate-900 sm:text-xl">
                                Camera Preview
                            </h2>

                            <span
                                className={`rounded-full px-3 py-1 text-xs font-medium ${cameraOn
                                        ? "bg-green-100 text-green-700"
                                        : "bg-slate-100 text-slate-600"
                                    }`}
                            >
                                {cameraOn ? "Camera active" : "Camera off"}
                            </span>
                        </div>

                        <div className="relative aspect-video min-h-[260px] overflow-hidden rounded-xl bg-slate-900 sm:min-h-[340px] xl:min-h-[420px]">
                            <video
                                ref={videoRef}
                                autoPlay
                                muted
                                playsInline
                                className={`h-full w-full object-cover ${cameraOn ? "block" : "hidden"
                                    }`}
                            />

                            {!cameraOn && (
                                <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 text-white">
                                    <CameraOff size={42} />
                                    <p className="text-sm text-slate-300">
                                        Camera preview will appear here
                                    </p>
                                </div>
                            )}
                        </div>

                        {error && (
                            <p
                                role="alert"
                                className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
                            >
                                {error}
                            </p>
                        )}

                        <div className="mt-5 flex flex-wrap gap-3">
                            {!cameraOn ? (
                                <button
                                    onClick={startDetection}
                                    disabled={loading}
                                    className="flex items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3 font-medium text-white transition hover:bg-teal-800 disabled:opacity-60"
                                >
                                    {loading ? (
                                        <Loader2
                                            className="animate-spin"
                                            size={18}
                                        />
                                    ) : (
                                        <Camera size={18} />
                                    )}
                                    {loading
                                        ? "Starting camera..."
                                        : "Start Analysis"}
                                </button>
                            ) : (
                                <button
                                    onClick={stopCamera}
                                    className="flex items-center gap-2 rounded-xl bg-red-600 px-5 py-3 font-medium text-white transition hover:bg-red-700"
                                >
                                    <CameraOff size={18} />
                                    Stop Camera
                                </button>
                            )}
                        </div>
                    </section>

                    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7 lg:col-span-5 2xl:p-8">
                        <h2 className="font-semibold text-slate-900">
                            Expression Signals
                        </h2>

                        <div className="mt-4 rounded-xl bg-teal-50 p-4">
                            <p className="text-sm text-teal-800">
                                Face detection
                            </p>

                            <p className="mt-1 text-lg font-bold text-teal-900">
                                {cameraOn
                                    ? faceDetected
                                        ? "Face detected"
                                        : "No face detected"
                                    : "Waiting for camera"}
                            </p>
                        </div>

                        <div className="mt-5">
                            <h3 className="mb-3 text-sm font-semibold text-slate-700">
                                Facial movement signals
                            </h3>

                            {!faceDetected || signals.length === 0 ? (
                                <p className="text-sm text-slate-500">
                                    {cameraOn
                                        ? "Keep your face visible to the camera."
                                        : "Start the camera to view expression signals."}
                                </p>
                            ) : (
                                <div className="space-y-4">
                                    {signals.map((signal) => (
                                        <div key={signal.name}>
                                            <div className="mb-1 flex justify-between gap-2 text-sm">
                                                <span className="text-slate-700">
                                                    {signal.name}
                                                </span>

                                                <span className="font-medium text-slate-900">
                                                    {Math.round(
                                                        signal.score * 100
                                                    )}
                                                    %
                                                </span>
                                            </div>

                                            <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                                                <div
                                                    className="h-full rounded-full bg-teal-600 transition-all"
                                                    style={{
                                                        width: `${Math.min(
                                                            signal.score * 100,
                                                            100
                                                        )}%`,
                                                    }}
                                                />
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        <div className="mt-6 rounded-xl border border-teal-200 bg-teal-50/70 p-4">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <h3 className="font-semibold text-teal-950">
                                    Average Facial Analysis
                                </h3>
                                <span className="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-teal-800">
                                    Recent 10 seconds
                                </span>
                            </div>

                            {!faceDetected || averageSignals.length === 0 ? (
                                <p className="mt-3 text-sm text-teal-800">
                                    Keep your face visible. Average movement values will appear after a few seconds.
                                </p>
                            ) : (
                                <>
                                    <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-2">
                                        {averageSignals.slice(0, 4).map((signal) => (
                                            <div
                                                key={signal.name}
                                                className="rounded-lg bg-white p-3"
                                            >
                                                <div className="flex items-center justify-between gap-2 text-sm">
                                                    <span className="text-slate-700">
                                                        {signal.name}
                                                    </span>
                                                    <strong className="text-teal-900">
                                                        {Math.round(signal.score * 100)}%
                                                    </strong>
                                                </div>
                                                <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
                                                    <div
                                                        className="h-full rounded-full bg-teal-600"
                                                        style={{
                                                            width: `${Math.min(signal.score * 100, 100)}%`,
                                                        }}
                                                    />
                                                </div>
                                            </div>
                                        ))}
                                    </div>

                                    <div className="mt-4 rounded-lg bg-white/80 p-3">
                                        <p className="text-sm font-semibold text-teal-950">
                                            Overall observation
                                        </p>
                                        <p className="mt-1 text-sm leading-6 text-teal-900">
                                            {averageSignals[0].score >= 0.15
                                                ? `Over the recent 10 seconds, the most noticeable movement signal is ${averageSignals[0].name.toLowerCase()} (${Math.round(averageSignals[0].score * 100)}%).`
                                                : "Facial movement signals have remained relatively low over the recent 10 seconds."}
                                            {averageSignals[1] && averageSignals[1].score >= 0.1
                                                ? ` ${averageSignals[1].name} is also noticeable at ${Math.round(averageSignals[1].score * 100)}%.`
                                                : ""}
                                        </p>
                                        <p className="mt-2 text-xs leading-5 text-slate-500">
                                            This summarizes facial movements only; it does not identify or confirm an emotion.
                                        </p>
                                    </div>
                                </>
                            )}
                        </div>

                        <div className="mt-6 flex items-start gap-2 rounded-xl bg-slate-50 p-3 text-xs leading-5 text-slate-600">
                            <ShieldCheck
                                size={17}
                                className="mt-0.5 shrink-0 text-teal-700"
                            />
                            Camera frames are processed in your browser. Only averaged numeric facial movement scores are saved when you stop the camera; no images or video are uploaded.
                        </div>
                    </section>
                </div>

                <div className="mt-8">
                    <VoiceEmotion onResults={handleVoiceResults} />
                </div>

                {(saveMessage || saveError) && (
                    <div className={`mt-6 rounded-xl p-4 text-sm ${saveError ? "border border-amber-200 bg-amber-50 text-amber-900" : "border border-emerald-200 bg-emerald-50 text-emerald-800"}`} role={saveError ? "alert" : "status"}>
                        {saveError || saveMessage}
                    </div>
                )}

                <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
                    <div className="flex items-center gap-3">
                        <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
                            <AudioLines size={24} />
                        </div>

                        <div>
                            <h2 className="text-xl font-semibold text-slate-900">
                                Combined Analysis
                            </h2>
                            <p className="text-sm text-slate-500">
                                Overview of facial and voice signals
                            </p>
                        </div>
                    </div>

                    <div className="mt-6 grid gap-5 md:grid-cols-2">
                        <div className="rounded-xl bg-teal-50 p-4">
                            <h3 className="font-semibold text-teal-900">
                                Facial Analysis
                            </h3>

                            <p className="mt-2 text-sm text-teal-800">
                                {faceDetected
                                    ? "Face detected. Facial movement signals are available."
                                    : "Start camera analysis to view facial signals."}
                            </p>

                            {averageSignals.length > 0 && (
                                <div className="mt-3 space-y-2">
                                    <p className="text-xs font-medium text-teal-800">
                                        Recent 10-second averages
                                    </p>
                                    {averageSignals.slice(0, 3).map((signal) => (
                                        <div
                                            key={signal.name}
                                            className="flex justify-between gap-2 text-sm text-teal-900"
                                        >
                                            <span>{signal.name}</span>
                                            <strong>
                                                {Math.round(
                                                    signal.score * 100
                                                )}
                                                %
                                            </strong>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        <div className="rounded-xl bg-sky-50 p-4">
                            <h3 className="font-semibold text-sky-900">
                                Voice Analysis
                            </h3>

                            {voiceResults.length > 0 ? (
                                <>
                                    <p className="mt-2 text-sm text-sky-800">
                                        Highest predicted vocal pattern
                                    </p>

                                    <div className="mt-2 flex items-center justify-between gap-2">
                                        <span className="text-lg font-bold capitalize text-sky-900">
                                            {voiceResults[0].label.replace(
                                                /[_-]/g,
                                                " "
                                            )}
                                        </span>

                                        <span className="rounded-full bg-white px-3 py-1 font-bold text-sky-900">
                                            {Math.round(
                                                voiceResults[0].score * 100
                                            )}
                                            %
                                        </span>
                                    </div>
                                </>
                            ) : (
                                <p className="mt-2 text-sm text-sky-800">
                                    Record your voice to view vocal pattern
                                    predictions.
                                </p>
                            )}
                        </div>
                    </div>

                    <p className="mt-4 text-xs leading-5 text-slate-500">
                        These are separate AI-generated signals. They are
                        not combined into a confirmed emotion, psychological
                        assessment, or medical diagnosis.
                    </p>
                </section>

                <p className="mt-6 text-xs leading-5 text-slate-500">
                    Facial scores represent facial movement signals, while
                    voice predictions reflect vocal patterns. Neither should
                    be used alone to assess a person's psychological state.
                </p>
            </div>
        </main>
    );
}
