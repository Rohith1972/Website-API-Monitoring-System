import { useEffect, useState } from 'react';
import { Activity, CheckCircle2, Clock, Server, ShieldCheck, XCircle } from 'lucide-react';
import axiosClient from './api/axiosClient';

const STATUS_BADGE_MAP = {
  ok: {
    label: 'API Online',
    className: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Icon: CheckCircle2,
  },
  checking: {
    label: 'Checking API...',
    className: 'bg-amber-50 text-amber-700 border-amber-200',
    Icon: Clock,
  },
  error: {
    label: 'API Unreachable',
    className: 'bg-rose-50 text-rose-700 border-rose-200',
    Icon: XCircle,
  },
};

function App() {
  const [apiState, setApiState] = useState({ status: 'checking', info: null });

  useEffect(() => {
    let active = true;
    axiosClient
      .get('/health')
      .then((res) => {
        if (active) {
          setApiState({ status: 'ok', info: res.data });
        }
      })
      .catch(() => {
        if (active) {
          setApiState({ status: 'error', info: null });
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const badge = STATUS_BADGE_MAP[apiState.status];
  const BadgeIcon = badge.Icon;

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold leading-tight text-slate-900">MonitorPulse</h1>
              <p className="text-xs text-slate-500">Website &amp; API Monitoring SaaS</p>
            </div>
          </div>

          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${badge.className}`}
          >
            <BadgeIcon className="h-3.5 w-3.5" />
            {badge.label}
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
            Phase 2 Complete — Environment Initialized
          </p>
          <h2 className="mt-2 text-2xl font-bold text-slate-900">
            Your monitoring platform foundation is ready.
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-slate-600">
            FastAPI backend, Celery background workers, Redis broker, MySQL 8.0 database, and React
            frontend are scaffolded and ready for Phase 3 (Database models, Alembic migrations, and
            JWT authentication).
          </p>

          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <Server className="h-5 w-5 text-brand-600" />
              <h3 className="mt-2 text-sm font-semibold text-slate-900">Backend API</h3>
              <p className="mt-1 text-xs text-slate-600">
                {apiState.info
                  ? `${apiState.info.service} v${apiState.info.version} (${apiState.info.environment})`
                  : 'Start FastAPI on port 8000 to verify live connectivity.'}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <Clock className="h-5 w-5 text-brand-600" />
              <h3 className="mt-2 text-sm font-semibold text-slate-900">Background Workers</h3>
              <p className="mt-1 text-xs text-slate-600">
                Celery Beat + Redis queues configured for monitoring, alerts, SSL, and AI analysis.
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <ShieldCheck className="h-5 w-5 text-brand-600" />
              <h3 className="mt-2 text-sm font-semibold text-slate-900">Security First</h3>
              <p className="mt-1 text-xs text-slate-600">
                Security headers, request IDs, and log secret redaction active from day one.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
