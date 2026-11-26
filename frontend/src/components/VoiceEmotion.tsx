
"use client";

import { useRef, useState } from "react";
import { AudioLines, Mic, MicOff, Loader2, ShieldCheck } from "lucide-react";

type Prediction = {
    label: string;
    score: number;
};

type VoiceEmotionProps = {
    onResults: (predictions: Prediction[]) => void;
};

const MODEL_ID = "onnx-community/Speech-Emotion-Classification-ONNX";
const RECORD_SECONDS = 5;

// Convert model label codes into readable names for the results UI.
const formatPredictionLabel = (label: string): string => {
    const normalized = label.trim().toUpperCase().replace(/[\s_-]+/g, "");

    const labelNames: Record<string, string> = {
        DIS: "Disgust",
        DISGUST: "Disgust",
        SAD: "Sadness",
        SADNESS: "Sadness",
        CAL: "Calm",
        CALM: "Calm",
        FEA: "Fear",
        FEAR: "Fear",
        NEU: "Neutral",
        NEUTRAL: "Neutral",
        HAP: "Happiness",
        HAPPY: "Happiness",
        HAPPINESS: "Happiness",
        ANG: "Anger",
        ANGRY: "Anger",
        ANGER: "Anger",
        SUR: "Surprise",
        SURPRISED: "Surprise",
        SURPRISE: "Surprise",
    };

    return labelNames[normalized] ?? label.replace(/[_-]/g, " ");
};

export default function VoiceEmotion({ onResults }: VoiceEmotionProps) {
    const streamRef = useRef<MediaStream | null>(null);
    const recorderRef = useRef<MediaRecorder | null>(null);
    const countdownIntervalRef = useRef<number | null>(null);
    const recordingTimeoutRef = useRef<number | null>(null);

    const [recording, setRecording] = useState(false);
    const [countdown, setCountdown] = useState(0);
    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState("Ready to record");
    const [error, setError] = useState("");
    const [results, setResults] = useState<Prediction[]>([]);

    const clearCountdown = () => {
        if (countdownIntervalRef.current !== null) {
            window.clearInterval(countdownIntervalRef.current);
            countdownIntervalRef.current = null;
        }

        if (recordingTimeoutRef.current !== null) {
            window.clearTimeout(recordingTimeoutRef.current);
            recordingTimeoutRef.current = null;
        }

        setCountdown(0);
    };

    const classifyAudio = async (blob: Blob) => {
        setLoading(true);
        setStatus("Preparing audio...");
        setError("");

        let audioContext: AudioContext | null = null;

        try {
            audioContext = new AudioContext();

            const buffer = await audioContext.decodeAudioData(
                await blob.arrayBuffer()
            );

            const channelCount = buffer.numberOfChannels;
            const mono = new Float32Array(buffer.length);

            for (let channel = 0; channel < channelCount; channel++) {
                const data = buffer.getChannelData(channel);

                for (let i = 0; i < data.length; i++) {
                    mono[i] += data[i] / channelCount;
                }
            }

            // Resample audio to 16 kHz.
            const targetRate = 16000;
            const ratio = buffer.sampleRate / targetRate;
            const outputLength = Math.floor(mono.length / ratio);
            const resampled = new Float32Array(outputLength);

            for (let i = 0; i < outputLength; i++) {
                const position = i * ratio;
                const left = Math.floor(position);
                const right = Math.min(left + 1, mono.length - 1);
                const fraction = position - left;

                resampled[i] =
                    mono[left] * (1 - fraction) +
                    mono[right] * fraction;
            }

            // Check whether the recording contains audible speech.
            const rms = Math.sqrt(
                resampled.reduce((sum, value) => sum + value * value, 0) /
                Math.max(resampled.length, 1)
            );

            if (rms < 0.005) {
                throw new Error(
                    "No clear speech detected. Please speak and try again."
                );
            }

            setStatus("Loading AI model (first use may take a while)...");

            const { pipeline, env } = await import("@huggingface/transformers");

            env.allowLocalModels = false;

            const classifier = await pipeline(
                "audio-classification",
                MODEL_ID,
                {
                    device: "wasm",
                    dtype: "q8",
                }
            );

            setStatus("Analysing voice...");

            const predictions = (await classifier(resampled, {
                top_k: 5,
            })) as Prediction[];

            const topPredictions = predictions.slice(0, 5);

            setResults(topPredictions);
            onResults(topPredictions);

            setStatus("Analysis complete");
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Voice analysis failed. Please try again."
            );
            setStatus("Analysis failed");
        } finally {
            await audioContext?.close().catch(() => undefined);
            setLoading(false);
        }
    };

    const startRecording = async () => {
        setError("");
        setResults([]);
        onResults([]);

        try {
            if (!navigator.mediaDevices?.getUserMedia) {
                throw new Error(
                    "Microphone access requires HTTPS or localhost."
                );
            }

            if (typeof MediaRecorder === "undefined") {
                throw new Error(
                    "Audio recording is not supported by this browser."
                );
            }

            const stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                },
            });

            streamRef.current = stream;

            const mimeType = [
                "audio/webm;codecs=opus",
                "audio/webm",
                "audio/mp4",
            ].find((type) => MediaRecorder.isTypeSupported(type));

            const recorder = mimeType
                ? new MediaRecorder(stream, { mimeType })
                : new MediaRecorder(stream);

            recorderRef.current = recorder;

            const chunks: BlobPart[] = [];

            recorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    chunks.push(event.data);
                }
            };

            recorder.onstop = () => {
                clearCountdown();

                const blob = new Blob(chunks, {
                    type: recorder.mimeType || "audio/webm",
                });

                stream.getTracks().forEach((track) => track.stop());

                streamRef.current = null;
                recorderRef.current = null;

                setRecording(false);

                if (blob.size > 0) {
                    void classifyAudio(blob);
                } else {
                    setError("Recording was empty. Please try again.");
                    setStatus("Recording failed");
                }
            };

            recorder.onerror = () => {
                clearCountdown();

                stream.getTracks().forEach((track) => track.stop());

                streamRef.current = null;
                recorderRef.current = null;

                setRecording(false);
                setError("Microphone recording failed.");
                setStatus("Recording failed");
            };

            recorder.start();

            setCountdown(RECORD_SECONDS);

            countdownIntervalRef.current = window.setInterval(() => {
                setCountdown((current) => Math.max(0, current - 1));
            }, 1000);

            setRecording(true);
            setStatus(`Recording for ${RECORD_SECONDS} seconds...`);

            recordingTimeoutRef.current = window.setTimeout(() => {
                if (recorder.state === "recording") {
                    recorder.stop();
                }
            }, RECORD_SECONDS * 1000);
        } catch (err) {
            clearCountdown();

            streamRef.current?.getTracks().forEach((track) => track.stop());
            streamRef.current = null;

            setRecording(false);

            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to access the microphone."
            );
        }
    };

    const stopRecording = () => {
        if (recorderRef.current?.state === "recording") {
            recorderRef.current.stop();
        }
    };

    return (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <div className="flex items-center gap-3">
                <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
                    <AudioLines size={24} />
                </div>

                <div>
                    <h2 className="text-xl font-semibold text-slate-900">
                        Voice Emotion Analysis
                    </h2>
                    <p className="text-sm text-slate-500">
                        Record a short voice sample for analysis
                    </p>
                </div>
            </div>

            <div className="mt-5 rounded-xl bg-slate-50 p-4">
                <div className="flex items-center justify-between gap-3">
                    <div>
                        <p className="text-sm text-slate-600">
                            Recording Status
                        </p>
                        <p className="mt-1 font-medium text-slate-900">
                            {status}
                        </p>
                    </div>

                    {recording && (
                        <span className="flex items-center gap-2 rounded-full bg-red-100 px-3 py-1 text-sm font-semibold text-red-700">
                            <span className="h-2 w-2 animate-pulse rounded-full bg-red-600" />
                            REC
                        </span>
                    )}
                </div>

                {recording && (
                    <div className="mt-4 flex items-center justify-center gap-2">
                        <span className="text-sm text-slate-600">
                            Time remaining
                        </span>
                        <span className="text-3xl font-bold tabular-nums text-teal-700">
                            {countdown}s
                        </span>
                    </div>
                )}
            </div>

            <div className="mt-5 flex flex-wrap gap-3">
                {!recording ? (
                    <button
                        onClick={startRecording}
                        disabled={loading}
                        className="flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-3 font-medium text-white hover:bg-teal-800 disabled:opacity-60"
                    >
                        {loading ? (
                            <Loader2 size={18} className="animate-spin" />
                        ) : (
                            <Mic size={18} />
                        )}
                        {loading ? "Please wait..." : "Record 5 Seconds"}
                    </button>
                ) : (
                    <button
                        onClick={stopRecording}
                        className="flex items-center gap-2 rounded-xl bg-red-600 px-5 py-3 font-medium text-white hover:bg-red-700"
                    >
                        <MicOff size={18} />
                        Stop Recording
                    </button>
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

            {results.length > 0 && (
                <div className="mt-6 space-y-4">
                    <h3 className="font-semibold text-slate-800">
                        Voice Expression Results
                    </h3>

                    <div className="rounded-xl border border-teal-200 bg-teal-50 p-4">
                        <p className="text-sm font-medium text-teal-800">
                            Highest predicted vocal pattern
                        </p>

                        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                            <span className="text-2xl font-bold capitalize text-teal-900">
                                {formatPredictionLabel(results[0].label)}
                            </span>

                            <span className="rounded-full bg-white px-3 py-1 text-lg font-bold text-teal-800">
                                {Math.round(results[0].score * 100)}%
                            </span>
                        </div>
                    </div>

                    <div className="space-y-4">
                        {results.map((item, index) => (
                            <div
                                key={item.label}
                                className="rounded-xl border border-slate-200 p-3"
                            >
                                <div className="mb-2 flex items-center justify-between gap-3">
                                    <span className="min-w-0 flex-1 break-words text-sm font-medium capitalize text-slate-700">
                                        {formatPredictionLabel(item.label)}
                                        {index === 0 && (
                                            <span className="ml-2 text-xs text-teal-700">
                                                Top result
                                            </span>
                                        )}
                                    </span>

                                    <span className="shrink-0 text-sm font-bold text-slate-900">
                                        {Math.round(item.score * 100)}%
                                    </span>
                                </div>

                                <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                                    <div
                                        className={`h-full rounded-full transition-all duration-500 ${index === 0
                                            ? "bg-teal-600"
                                            : "bg-slate-400"
                                            }`}
                                        style={{
                                            width: `${Math.min(item.score * 100, 100)}%`,
                                        }}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            <div className="mt-6 flex items-start gap-2 rounded-xl bg-teal-50 p-3 text-xs leading-5 text-teal-900">
                <ShieldCheck size={17} className="mt-0.5 shrink-0" />
                Audio is processed in your browser. This component does not
                upload or save your recording.
            </div>

            <p className="mt-4 text-xs leading-5 text-slate-500">
                Predictions reflect vocal patterns, not confirmed emotions or
                mental health diagnoses. This model is trained on English
                speech; results for Hindi and other languages may be unreliable.
            </p>
        </section>
    );
}
