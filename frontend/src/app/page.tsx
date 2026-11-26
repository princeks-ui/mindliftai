import Link from "next/link";
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  HeartPulse,
  MessageCircleHeart,
  ShieldCheck,
  Sparkles,
  Activity,
} from "lucide-react";

const features = [
  {
    icon: Activity,
    title: "Wellness Assessment",
    description:
      "Structured assessments help students reflect on their current wellbeing and track changes over time.",
  },
  {
    icon: Brain,
    title: "AI-Powered Insights",
    description:
      "MindLift combines intelligent analysis with transparent indicators to support early awareness.",
  },
  {
    icon: MessageCircleHeart,
    title: "AI Companion",
    description:
      "A supportive conversational experience for wellbeing guidance, resources and everyday coping strategies.",
  },
  {
    icon: ShieldCheck,
    title: "Privacy First",
    description:
      "Consent, secure access and role-based permissions are built into the platform architecture.",
  },
];

const steps = [
  {
    number: "01",
    title: "Reflect",
    description: "Complete a short wellbeing assessment.",
  },
  {
    number: "02",
    title: "Understand",
    description: "Review your personal wellbeing indicators and trends.",
  },
  {
    number: "03",
    title: "Take Action",
    description: "Explore helpful resources or connect with human support.",
  },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      {/* Navigation */}
      <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
        <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-5 sm:px-8 lg:px-10">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-white shadow-sm">
              <HeartPulse size={22} strokeWidth={2.2} />
            </div>

            <div>
              <div className="text-lg font-bold tracking-tight text-slate-950">
                MindLift
                <span className="text-teal-700"> AI</span>
              </div>
              <div className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-500">
                Student Wellness
              </div>
            </div>
          </Link>

          <nav className="hidden items-center gap-8 md:flex">
            <a
              href="#features"
              className="text-sm font-medium text-slate-600 transition hover:text-teal-700"
            >
              Features
            </a>

            <a
              href="#how-it-works"
              className="text-sm font-medium text-slate-600 transition hover:text-teal-700"
            >
              How It Works
            </a>

            <a
              href="#privacy"
              className="text-sm font-medium text-slate-600 transition hover:text-teal-700"
            >
              Privacy
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="hidden rounded-lg px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 sm:block"
            >
              Sign In
            </Link>

            <Link
              href="/register"
              className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-800"
            >
              Get Started
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 -z-10 bg-[radial-gradient(circle_at_top_right,rgba(20,184,166,0.14),transparent_35%),radial-gradient(circle_at_bottom_left,rgba(37,99,235,0.08),transparent_30%)]" />

        <div className="mx-auto grid max-w-7xl items-center gap-14 px-5 pb-20 pt-16 sm:px-8 lg:grid-cols-2 lg:px-10 lg:pb-28 lg:pt-24">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3.5 py-2 text-xs font-semibold text-teal-800">
              <Sparkles size={14} />
              AI-powered student wellbeing platform
            </div>

            <h1 className="max-w-3xl text-4xl font-bold tracking-tight text-slate-950 sm:text-5xl lg:text-6xl lg:leading-[1.08]">
              Understand how you&apos;re doing.
              <span className="block text-teal-700">
                Take the next step with confidence.
              </span>
            </h1>

            <p className="mt-6 max-w-2xl text-base leading-7 text-slate-600 sm:text-lg">
              MindLift AI brings together structured wellbeing assessments,
              intelligent insights, supportive conversations and access to
              helpful resources in one secure student-focused platform.
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/register"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-teal-700 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-teal-700/15 transition hover:bg-teal-800"
              >
                Start Your Journey
                <ArrowRight size={18} />
              </Link>

              <a
                href="#how-it-works"
                className="inline-flex items-center justify-center rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-semibold text-slate-700 transition hover:border-slate-400 hover:bg-slate-50"
              >
                Explore MindLift
              </a>
            </div>

            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-sm text-slate-500">
              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-teal-700" />
                Student-focused
              </span>

              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-teal-700" />
                Privacy-conscious
              </span>

              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-teal-700" />
                Human support pathway
              </span>
            </div>
          </div>

          {/* Hero visual */}
          <div className="relative mx-auto w-full max-w-xl">
            <div className="absolute -inset-6 rounded-[2rem] bg-teal-200/30 blur-3xl" />

            <div className="relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-5 shadow-2xl shadow-slate-900/10">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                <div>
                  <p className="text-xs font-medium text-slate-500">
                    Personal Wellness
                  </p>
                  <h2 className="mt-1 text-lg font-bold text-slate-950">
                    Your Overview
                  </h2>
                </div>

                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <Brain size={21} />
                </div>
              </div>

              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-2xl bg-slate-50 p-4">
                  <p className="text-xs text-slate-500">Wellness</p>
                  <p className="mt-2 text-2xl font-bold text-slate-950">
                    —
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Complete assessment
                  </p>
                </div>

                <div className="rounded-2xl bg-teal-50 p-4">
                  <p className="text-xs text-teal-700">Support</p>
                  <p className="mt-2 text-2xl font-bold text-teal-900">
                    Ready
                  </p>
                  <p className="mt-1 text-xs text-teal-700">
                    Resources available
                  </p>
                </div>
              </div>

              <div className="mt-4 rounded-2xl border border-slate-200 p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">
                      Wellness journey
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Your personal trend will appear here
                    </p>
                  </div>

                  <Activity size={20} className="text-teal-700" />
                </div>

                <div className="mt-6 flex h-28 items-end gap-2">
                  {[35, 52, 42, 65, 55, 72, 62, 78].map((height, index) => (
                    <div
                      key={index}
                      className="flex-1 rounded-t-md bg-teal-100"
                      style={{ height: `${height}%` }}
                    >
                      <div
                        className="h-full rounded-t-md bg-teal-600"
                        style={{ opacity: 0.35 + index * 0.06 }}
                      />
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-4 flex items-center gap-3 rounded-2xl bg-slate-950 p-4 text-white">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/10">
                  <MessageCircleHeart size={20} />
                </div>

                <div>
                  <p className="text-sm font-semibold">Need someone to talk to?</p>
                  <p className="mt-0.5 text-xs text-slate-300">
                    Explore MindLift&apos;s support options.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Trust strip */}
      <section className="border-y border-slate-200 bg-white">
        <div className="mx-auto grid max-w-7xl gap-6 px-5 py-8 sm:grid-cols-3 sm:px-8 lg:px-10">
          {[
            ["Secure by design", "Role-based access and privacy-conscious architecture"],
            ["AI-assisted", "Multiple intelligent analysis modules can work together"],
            ["Human-centered", "Technology supports people rather than replacing them"],
          ].map(([title, description]) => (
            <div key={title} className="flex gap-3">
              <ShieldCheck className="mt-0.5 shrink-0 text-teal-700" size={21} />
              <div>
                <p className="text-sm font-semibold text-slate-900">{title}</p>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  {description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="bg-slate-50 py-20 lg:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-10">
          <div className="max-w-2xl">
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-teal-700">
              Platform
            </p>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              One platform for a complete wellbeing journey.
            </h2>

            <p className="mt-4 text-base leading-7 text-slate-600">
              MindLift is designed as a connected system instead of a
              collection of isolated AI features.
            </p>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {features.map((feature) => {
              const Icon = feature.icon;

              return (
                <article
                  key={feature.title}
                  className="group rounded-2xl border border-slate-200 bg-white p-6 transition duration-200 hover:-translate-y-1 hover:border-teal-200 hover:shadow-xl hover:shadow-slate-900/5"
                >
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-50 text-teal-700 transition group-hover:bg-teal-700 group-hover:text-white">
                    <Icon size={23} />
                  </div>

                  <h3 className="mt-5 text-lg font-bold text-slate-950">
                    {feature.title}
                  </h3>

                  <p className="mt-3 text-sm leading-6 text-slate-600">
                    {feature.description}
                  </p>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="bg-white py-20 lg:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-10">
          <div className="text-center">
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-teal-700">
              How it works
            </p>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              Simple for students. Built for scale.
            </h2>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {steps.map((step) => (
              <div
                key={step.number}
                className="relative rounded-2xl border border-slate-200 bg-slate-50 p-7"
              >
                <span className="text-sm font-bold text-teal-700">
                  {step.number}
                </span>

                <h3 className="mt-4 text-xl font-bold text-slate-950">
                  {step.title}
                </h3>

                <p className="mt-2 text-sm leading-6 text-slate-600">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Privacy */}
      <section id="privacy" className="bg-slate-950 py-20 text-white lg:py-24">
        <div className="mx-auto grid max-w-7xl gap-10 px-5 sm:px-8 lg:grid-cols-2 lg:px-10">
          <div>
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-white/10">
              <ShieldCheck size={24} />
            </div>

            <h2 className="mt-6 text-3xl font-bold tracking-tight sm:text-4xl">
              Privacy and responsible AI are part of the design.
            </h2>
          </div>

          <div className="space-y-5 text-sm leading-7 text-slate-300">
            <p>
              MindLift is designed as a screening and support platform, not
              as a medical diagnostic system.
            </p>

            <p>
              Optional sensitive inputs such as voice and camera data will
              require appropriate consent. Access to personal information is
              controlled through authentication and role-based permissions.
            </p>

            <p>
              AI-generated outputs are treated as assistance and indicators,
              with appropriate limitations and pathways to human support.
            </p>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="bg-teal-700 py-16">
        <div className="mx-auto max-w-4xl px-5 text-center sm:px-8">
          <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Start building a healthier student experience.
          </h2>

          <p className="mx-auto mt-4 max-w-2xl text-sm leading-6 text-teal-50 sm:text-base">
            Begin with a simple assessment and discover the support tools
            available through MindLift AI.
          </p>

          <Link
            href="/register"
            className="mt-7 inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3.5 text-sm font-bold text-teal-800 shadow-lg transition hover:bg-teal-50"
          >
            Get Started
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800 bg-slate-950 text-slate-400">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-5 py-8 text-xs sm:px-8 md:flex-row md:items-center md:justify-between lg:px-10">
          <div>
            <span className="font-semibold text-white">MindLift AI</span>
            <span className="mx-2">•</span>
            Student Mental Wellness Platform
          </div>

          <p>
            © {new Date().getFullYear()} MindLift AI. Built as a student
            project.
          </p>
        </div>
      </footer>
    </main>
  );
}