import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Bell,
  ChevronDown,
  FileText,
  Globe,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const STEPS = [
  {
    number: '1',
    Icon: Globe,
    title: 'Add a website or API',
    description:
      'Enter your URL, choose an interval and expected HTTP status code, and optionally attach encrypted headers or a Bearer token.',
  },
  {
    number: '2',
    Icon: Activity,
    title: 'Automatic checks run 24/7',
    description:
      'Background workers check your endpoint safely, measure response time, validate JSON responses, and inspect SSL certificates.',
  },
  {
    number: '3',
    Icon: Sparkles,
    title: 'Alerts & AI root-cause hints',
    description:
      'When failures pass your threshold, one incident opens, alerts go out via Email, Telegram, Discord, or Webhook, and AI helps explain why.',
  },
];

const HIGHLIGHTS = [
  { Icon: Globe, label: 'Website & REST API Monitoring' },
  { Icon: AlertOctagon, label: 'Automatic Incident & Recovery Tracking' },
  { Icon: Bell, label: 'Email, Telegram, Discord & Webhooks' },
  { Icon: ShieldCheck, label: 'SSL Expiry Warnings & SSRF Protection' },
  { Icon: FileText, label: 'Interactive Charts, CSV & PDF Reports' },
  { Icon: Sparkles, label: 'Optional Groq / Gemini AI Analysis' },
];

export default function Landing() {
  const { user } = useAuth();
  const [showHowItWorks, setShowHowItWorks] = useState(false);
  const detailsRef = useRef(null);

  const handleOpenHowItWorks = () => {
    setShowHowItWorks(true);
    window.setTimeout(() => {
      detailsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 50);
  };

  useEffect(() => {
    if (showHowItWorks) {
      detailsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [showHowItWorks]);

  return (
    <div className="flex min-h-screen flex-col bg-white text-slate-900">
      {/* Navbar */}
      <header className="sticky top-0 z-30 h-16 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-full max-w-6xl items-center justify-between px-4 sm:px-6">
          <button
            type="button"
            onClick={() => {
              setShowHowItWorks(false);
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
            className="flex items-center gap-2.5"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900">MonitorPulse</span>
          </button>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={handleOpenHowItWorks}
              className="hidden rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 sm:inline-flex"
            >
              How it works
            </button>

            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-700"
              >
                Go to Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700"
                >
                  Sign up
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero — fills viewport cleanly on initial load */}
      <main className="flex-1">
        <section className="relative flex min-h-[calc(100vh-4rem)] items-center justify-center overflow-hidden bg-gradient-to-b from-slate-50 to-white">
          <div className="mx-auto max-w-4xl px-4 py-16 text-center sm:px-6">
            <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
              Simple, reliable{' '}
              <span className="text-brand-600">website &amp; API monitoring.</span>
            </h1>

            <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Track uptime, response times, SSL certificates, and outages automatically — with
              instant alerts and AI-powered incident explanations.
            </p>

            <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
              {user ? (
                <Link
                  to="/dashboard"
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-7 py-3 text-sm font-semibold text-white shadow-md shadow-brand-600/20 transition hover:bg-brand-700 sm:w-auto"
                >
                  Go to Dashboard <ArrowRight className="h-4 w-4" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-7 py-3 text-sm font-semibold text-white shadow-md shadow-brand-600/20 transition hover:bg-brand-700 sm:w-auto"
                  >
                    Sign up <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex w-full items-center justify-center rounded-xl border border-slate-300 bg-white px-7 py-3 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 sm:w-auto"
                  >
                    Login
                  </Link>
                </>
              )}
              <button
                type="button"
                onClick={handleOpenHowItWorks}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-5 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 sm:w-auto"
              >
                How it works
                <ChevronDown
                  className={`h-4 w-4 transition-transform ${showHowItWorks ? 'rotate-180' : ''}`}
                />
              </button>
            </div>
          </div>
        </section>

        {/* Below-the-fold content — revealed only when "How it works" is clicked */}
        {showHowItWorks && (
          <div ref={detailsRef} className="border-t border-slate-200">
            <section id="how-it-works" className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
              <div className="mx-auto max-w-2xl text-center">
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
                  How it works
                </p>
                <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
                  Start monitoring in 3 simple steps
                </h2>
                <p className="mt-3 text-sm text-slate-600 sm:text-base">
                  Everything runs automatically in the background so you only hear about real issues.
                </p>
              </div>

              <div className="relative mt-14 grid gap-6 md:grid-cols-3">
                {STEPS.map(({ number, Icon, title, description }) => (
                  <div
                    key={number}
                    className="relative flex flex-col rounded-2xl border border-slate-200 bg-white p-7 shadow-sm transition hover:border-brand-200 hover:shadow-md"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-slate-100 text-xs font-bold text-slate-700">
                        {number}
                      </span>
                    </div>
                    <h3 className="mt-5 text-lg font-semibold text-slate-900">{title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
                  </div>
                ))}
              </div>

              <div className="mt-14 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {HIGHLIGHTS.map(({ Icon, label }) => (
                  <div
                    key={label}
                    className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-medium text-slate-700"
                  >
                    <Icon className="h-4 w-4 shrink-0 text-brand-600" />
                    <span>{label}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Bottom CTA */}
            <section className="border-t border-slate-200 bg-slate-50">
              <div className="mx-auto max-w-4xl px-4 py-16 text-center sm:px-6">
                <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                  Ready to get started?
                </h2>
                <p className="mt-2 text-sm text-slate-600">
                  Create your free account or sign in to view your monitors.
                </p>
                <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
                  {user ? (
                    <Link
                      to="/dashboard"
                      className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-6 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700"
                    >
                      Go to Dashboard <ArrowRight className="h-4 w-4" />
                    </Link>
                  ) : (
                    <>
                      <Link
                        to="/register"
                        className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-6 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700 sm:w-auto"
                      >
                        Sign up <ArrowRight className="h-4 w-4" />
                      </Link>
                      <Link
                        to="/login"
                        className="inline-flex w-full items-center justify-center rounded-xl border border-slate-300 bg-white px-6 py-2.5 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 sm:w-auto"
                      >
                        Login
                      </Link>
                    </>
                  )}
                </div>
              </div>
            </section>

            {/* Footer */}
            <footer className="bg-slate-900 text-slate-300">
              <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
                <div className="grid gap-10 md:grid-cols-4">
                  <div className="md:col-span-2">
                    <button
                      type="button"
                      onClick={() => {
                        setShowHowItWorks(false);
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                      }}
                      className="inline-flex items-center gap-2.5"
                    >
                      <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white">
                        <Activity className="h-5 w-5" />
                      </div>
                      <span className="text-lg font-bold tracking-tight text-white">MonitorPulse</span>
                    </button>
                    <p className="mt-3 max-w-sm text-sm leading-relaxed text-slate-400">
                      Automated website, REST API, and SSL certificate monitoring with real-time
                      alerts, analytics, and AI-powered incident explanations.
                    </p>
                  </div>

                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                      Product
                    </h3>
                    <ul className="mt-4 space-y-2.5 text-sm text-slate-400">
                      <li>
                        <button
                          type="button"
                          onClick={handleOpenHowItWorks}
                          className="transition hover:text-white"
                        >
                          How it works
                        </button>
                      </li>
                      <li>
                        <Link to="/dashboard" className="transition hover:text-white">
                          Dashboard
                        </Link>
                      </li>
                      <li>
                        <Link to="/monitors" className="transition hover:text-white">
                          Monitors
                        </Link>
                      </li>
                      <li>
                        <Link to="/incidents" className="transition hover:text-white">
                          Incidents
                        </Link>
                      </li>
                    </ul>
                  </div>

                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                      Account
                    </h3>
                    <ul className="mt-4 space-y-2.5 text-sm text-slate-400">
                      <li>
                        <Link to="/login" className="transition hover:text-white">
                          Login
                        </Link>
                      </li>
                      <li>
                        <Link to="/register" className="transition hover:text-white">
                          Sign up
                        </Link>
                      </li>
                      <li>
                        <Link to="/forgot-password" className="transition hover:text-white">
                          Forgot password
                        </Link>
                      </li>
                    </ul>
                  </div>
                </div>

                <div className="mt-10 flex flex-col items-center justify-between gap-3 border-t border-slate-800 pt-6 text-xs text-slate-500 sm:flex-row">
                  <p>© {new Date().getFullYear()} MonitorPulse. All rights reserved.</p>
                  <p>React · FastAPI · MySQL · Celery · Redis</p>
                </div>
              </div>
            </footer>
          </div>
        )}
      </main>
    </div>
  );
}
