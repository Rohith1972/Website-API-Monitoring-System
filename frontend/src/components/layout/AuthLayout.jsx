import { Activity, ArrowLeft, CheckCircle2 } from 'lucide-react';
import { Link } from 'react-router-dom';

const POINTS = [
  'Automatic website, REST API, and SSL certificate checks',
  'Smart incidents with Email, Telegram, Discord & Webhook alerts',
  'Sanitized AI root-cause analysis powered by Groq or Gemini',
];

export default function AuthLayout({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen w-full bg-white lg:h-screen lg:grid-cols-2 lg:overflow-hidden">
      {/* Left Brand Panel (Desktop) */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-slate-900 p-12 text-white lg:flex">
        <div className="pointer-events-none absolute -left-24 -top-24 h-96 w-96 rounded-full bg-brand-600/25 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -right-24 h-96 w-96 rounded-full bg-indigo-500/20 blur-3xl" />

        <div className="relative z-10">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white shadow-lg shadow-brand-600/30">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-xl font-bold tracking-tight">MonitorPulse</span>
          </Link>
        </div>

        <div className="relative z-10 max-w-md space-y-6">
          <h2 className="text-3xl font-bold leading-tight tracking-tight xl:text-4xl">
            Monitor your websites &amp; APIs in real time.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Stay ahead of outages with reliable background checks, instant alerts, interactive
            uptime charts, and clear incident reports.
          </p>
          <ul className="space-y-3 pt-2">
            {POINTS.map((point) => (
              <li key={point} className="flex items-start gap-2.5 text-sm text-slate-200">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="relative z-10 text-xs text-slate-400">
          © {new Date().getFullYear()} MonitorPulse. Built for reliable uptime observability.
        </div>
      </div>

      {/* Right Form Panel */}
      <div className="flex flex-col justify-between overflow-y-auto px-6 py-8 sm:px-12 lg:px-16">
        <div className="flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-2 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900">MonitorPulse</span>
          </Link>

          <Link
            to="/"
            className="ml-auto inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 transition hover:text-slate-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to home
          </Link>
        </div>

        <div className="mx-auto my-auto w-full max-w-md py-8">
          <div className="mb-7">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {title}
            </h1>
            {subtitle && <p className="mt-1.5 text-sm text-slate-500">{subtitle}</p>}
          </div>
          {children}
        </div>

        <div className="h-4" />
      </div>
    </div>
  );
}
