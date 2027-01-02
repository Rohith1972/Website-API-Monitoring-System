import {
  Activity,
  AlertOctagon,
  ArrowRight,
  BarChart3,
  Bell,
  CheckCircle2,
  Clock,
  FileText,
  Lock,
  Radio,
  ShieldCheck,
  Sparkles,
  Zap,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    Icon: Radio,
    title: 'Website & REST API Checks',
    description:
      'Monitor HTTP/HTTPS sites and APIs using GET, POST, PUT, PATCH, or DELETE with custom status codes, headers, Bearer auth, and JSON path validation.',
  },
  {
    Icon: Zap,
    title: 'Scalable Background Engine',
    description:
      'Celery Beat schedules due checks into Redis queues so independent workers run HTTPX probes asynchronously without blocking the API.',
  },
  {
    Icon: AlertOctagon,
    title: 'Smart Incident Lifecycle',
    description:
      'Consecutive-failure thresholds eliminate false alarms, prevent duplicate open incidents, and auto-resolve with exact downtime calculation.',
  },
  {
    Icon: Bell,
    title: 'Multi-Channel Alerting',
    description:
      'Send deduplicated alerts for outages, recoveries, and SSL warnings via Email (SMTP), Telegram, Discord, and HMAC-signed webhooks.',
  },
  {
    Icon: ShieldCheck,
    title: 'SSL/TLS Expiry Monitoring',
    description:
      'Inspect live certificates for HTTPS targets, track issuers and remaining days, and get notified 30, 14, 7, and 1 day before expiry.',
  },
  {
    Icon: Sparkles,
    title: 'Sanitized AI Incident Analysis',
    description:
      'Generate root-cause hints with Groq or Gemini (plus deterministic fallback rules) separating confirmed facts from possible causes — zero secrets shared.',
  },
];

const STEPS = [
  {
    number: '01',
    title: 'Add your website or API',
    description:
      'Enter a URL, pick your expected HTTP status, interval, timeout, failure threshold, and optional encrypted headers or Bearer token.',
  },
  {
    number: '02',
    title: 'Automatic checks run 24/7',
    description:
      'Background workers probe your endpoint safely with SSRF protection, measure latency, validate responses, and record every result in MySQL.',
  },
  {
    number: '03',
    title: 'Act fast with alerts & insights',
    description:
      'Receive one clean alert when thresholds trip, review interactive charts and AI diagnostics, and export CSV or PDF uptime reports.',
  },
];

const SECURITY_POINTS = [
  'SSRF guard with DNS validation, IP pinning, and redirect re-checks',
  'Fernet encryption at rest for API tokens, headers, and webhook secrets',
  'Argon2id password hashing and rotating HttpOnly refresh tokens',
  'Strict per-user tenant isolation across every API resource',
  'Worker failures (INFRA_ERROR) excluded from uptime calculations',
  'Zero secrets or query credentials ever sent to AI providers',
];

const PREVIEW_MONITORS = [
  { name: 'Production Web App', url: 'https://app.example.com', status: 'UP', latency: '84 ms', uptime: '99.98%' },
  { name: 'Payments REST API', url: 'https://api.example.com/health', status: 'UP', latency: '126 ms', uptime: '99.95%' },
  { name: 'Checkout Webhook', url: 'https://hooks.example.com/v1', status: 'DOWN', latency: 'Timeout', uptime: '98.40%' },
  { name: 'Auth Identity Service', url: 'https://auth.example.com', status: 'UP', latency: '62 ms', uptime: '100.00%' },
];

const LATENCY_BARS = [32, 40, 36, 48, 38, 35, 58, 42, 34, 44, 37, 30, 39, 46, 33, 29, 41, 35];

export default function Landing() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900">MonitorPulse</span>
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex">
            <a href="#features" className="transition hover:text-slate-900">
              Features
            </a>
            <a href="#how-it-works" className="transition hover:text-slate-900">
              How it works
            </a>
            <a href="#security" className="transition hover:text-slate-900">
              Security
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
              >
                Go to Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
                >
                  Start monitoring <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-200 bg-white">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-80 bg-gradient-to-b from-brand-50/80 via-white to-transparent" />
        <div className="relative mx-auto max-w-6xl px-4 pb-16 pt-16 sm:px-6 sm:pt-20 lg:pb-24">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-2 rounded-full border border-brand-100 bg-brand-50 px-3.5 py-1 text-xs font-semibold text-brand-700">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
              </span>
              Real-time Website &amp; API Observability
            </span>

            <h1 className="mt-6 text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
              Know when your services go down —{' '}
              <span className="text-brand-600">before your users do.</span>
            </h1>

            <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              MonitorPulse automatically checks your websites, REST APIs, and SSL certificates in the
              background, tracks incidents with zero alert spam, and explains failures with
              sanitized AI diagnostics.
            </p>

            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link
                to={user ? '/dashboard' : '/register'}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-sm font-semibold text-white shadow-md shadow-brand-600/20 transition hover:bg-brand-700 sm:w-auto"
              >
                {user ? 'Open Dashboard' : 'Get started free'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#features"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 sm:w-auto"
              >
                Explore features
              </a>
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> SSRF-safe HTTPX probes
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Email, Telegram, Discord &amp; Webhooks
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> CSV &amp; PDF reports
              </span>
            </div>
          </div>

          {/* Product Preview Mockup */}
          <div className="mx-auto mt-14 max-w-5xl rounded-2xl border border-slate-200 bg-slate-900 p-2 shadow-2xl shadow-slate-900/15">
            <div className="flex items-center justify-between rounded-t-xl border-b border-slate-800 bg-slate-900 px-4 py-2.5">
              <div className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
              </div>
              <span className="rounded bg-slate-800 px-2.5 py-0.5 font-mono text-[11px] text-slate-300">
                app.monitorpulse.local/dashboard
              </span>
              <span className="text-[11px] text-emerald-400">Live preview</span>
            </div>

            <div className="grid gap-4 rounded-b-xl bg-slate-50 p-4 sm:p-6 lg:grid-cols-3">
              {/* Left 2 cols: Monitor list + latency bars */}
              <div className="space-y-4 lg:col-span-2">
                <div className="grid grid-cols-3 gap-3">
                  <div className="rounded-xl border border-slate-200 bg-white p-3.5">
                    <p className="text-[11px] font-medium text-slate-500">Overall Uptime</p>
                    <p className="mt-1 text-xl font-bold text-emerald-600">99.58%</p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-3.5">
                    <p className="text-[11px] font-medium text-slate-500">Avg Latency</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">91 ms</p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-3.5">
                    <p className="text-[11px] font-medium text-slate-500">Active Incidents</p>
                    <p className="mt-1 text-xl font-bold text-rose-600">1</p>
                  </div>
                </div>

                <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
                    <span className="text-xs font-semibold text-slate-800">Monitored Services</span>
                    <span className="text-[11px] text-slate-400">Updated every 20s</span>
                  </div>
                  <div className="divide-y divide-slate-100">
                    {PREVIEW_MONITORS.map((m) => (
                      <div key={m.name} className="flex items-center justify-between px-4 py-2.5 text-xs">
                        <div className="min-w-0 pr-3">
                          <p className="truncate font-semibold text-slate-900">{m.name}</p>
                          <p className="truncate text-[11px] text-slate-500">{m.url}</p>
                        </div>
                        <div className="flex items-center gap-4">
                          <span className="hidden text-slate-500 sm:inline">{m.uptime}</span>
                          <span className="w-14 text-right font-mono text-slate-700">{m.latency}</span>
                          <span
                            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                              m.status === 'UP'
                                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                                : 'border-rose-200 bg-rose-50 text-rose-700'
                            }`}
                          >
                            <span
                              className={`h-1.5 w-1.5 rounded-full ${
                                m.status === 'UP' ? 'bg-emerald-500' : 'bg-rose-500'
                              }`}
                            />
                            {m.status}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Right col: Response trend + AI analysis card */}
              <div className="flex flex-col gap-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                      <BarChart3 className="h-3.5 w-3.5 text-brand-600" /> Response Trend
                    </span>
                    <span className="text-[11px] text-slate-400">24h</span>
                  </div>
                  <div className="mt-4 flex h-20 items-end gap-1">
                    {LATENCY_BARS.map((height, idx) => (
                      <div
                        key={idx}
                        style={{ height: `${height + 20}%` }}
                        className="flex-1 rounded-t bg-brand-500/80 transition hover:bg-brand-600"
                      />
                    ))}
                  </div>
                </div>

                <div className="flex-1 rounded-xl border border-brand-200 bg-brand-50/60 p-4">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-brand-800">
                    <Sparkles className="h-3.5 w-3.5" /> AI Incident Analysis
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">
                    <span className="font-semibold text-slate-900">Confirmed:</span> 3 consecutive
                    request timeouts on Checkout Webhook (10s limit).
                  </p>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">
                    <span className="font-semibold text-slate-900">Possible cause:</span> Upstream
                    queue saturation or firewall latency spike. Check proxy logs before scaling.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
            Everything built in
          </p>
          <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
            Full-stack observability, without the bloat
          </h2>
          <p className="mt-3 text-sm text-slate-600 sm:text-base">
            From scheduled HTTP probes to encrypted API tokens, alerts, SSL checks, and PDF
            exports — every module works together cleanly.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ Icon, title, description }) => (
            <div
              key={title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-slate-900">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
              How it works
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
              Up and monitoring in under two minutes
            </h2>
          </div>

          <div className="mt-12 grid gap-8 md:grid-cols-3">
            {STEPS.map((step) => (
              <div key={step.number} className="relative rounded-2xl border border-slate-200 bg-slate-50 p-6">
                <span className="font-mono text-2xl font-extrabold text-brand-600/30">
                  {step.number}
                </span>
                <h3 className="mt-3 text-base font-semibold text-slate-900">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{step.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Security & Reliability */}
      <section id="security" className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="overflow-hidden rounded-3xl bg-slate-900 p-8 text-white shadow-xl sm:p-12">
          <div className="grid gap-10 lg:grid-cols-2 lg:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-800 px-3 py-1 text-xs font-semibold text-emerald-400">
                <Lock className="h-3.5 w-3.5" /> Security-First Architecture
              </span>
              <h2 className="mt-4 text-3xl font-bold tracking-tight">
                Engineered to protect your targets, tokens, and uptime metrics.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">
                Because monitoring tools accept arbitrary URLs and credentials, MonitorPulse enforces
                strict defense-in-depth at every layer — from DNS resolution to LLM prompt
                sanitization.
              </p>
              <div className="mt-6 flex flex-wrap gap-3 text-xs text-slate-300">
                <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5">
                  <Clock className="h-3.5 w-3.5 text-brand-400" /> FastAPI + Celery + Redis
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5">
                  <FileText className="h-3.5 w-3.5 text-brand-400" /> MySQL 8.0 + Alembic
                </span>
              </div>
            </div>

            <ul className="space-y-3">
              {SECURITY_POINTS.map((point) => (
                <li
                  key={point}
                  className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-800/60 px-4 py-3 text-sm text-slate-200"
                >
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
        <div className="rounded-3xl border border-brand-100 bg-gradient-to-r from-brand-600 to-indigo-600 px-6 py-14 text-center text-white shadow-lg sm:px-12">
          <h2 className="text-3xl font-bold tracking-tight">Ready to monitor your first service?</h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-blue-100 sm:text-base">
            Create an account, add a website or API endpoint, and let MonitorPulse watch it around
            the clock.
          </p>
          <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link
              to={user ? '/dashboard' : '/register'}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-semibold text-brand-700 shadow-sm transition hover:bg-blue-50"
            >
              {user ? 'Open Dashboard' : 'Create free account'}
              <ArrowRight className="h-4 w-4" />
            </Link>
            {!user && (
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-xl border border-white/30 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 py-8 text-xs text-slate-500 sm:flex-row sm:px-6">
          <div className="flex items-center gap-2 font-semibold text-slate-800">
            <Activity className="h-4 w-4 text-brand-600" />
            <span>MonitorPulse</span>
          </div>
          <p>Website &amp; API Monitoring SaaS — Built with React, FastAPI, MySQL, Celery &amp; Redis.</p>
          <div className="flex items-center gap-4">
            <Link to="/login" className="hover:text-slate-800">
              Sign in
            </Link>
            <Link to="/register" className="hover:text-slate-800">
              Register
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
