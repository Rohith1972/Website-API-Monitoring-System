import { zodResolver } from '@hookform/resolvers/zod';
import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Button, Card } from '../common/ui';

const monitorSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters').max(120),
  type: z.enum(['WEBSITE', 'API']),
  url: z
    .string()
    .url('Enter a valid URL (including https://)')
    .refine((v) => v.startsWith('http://') || v.startsWith('https://'), {
      message: 'URL must start with http:// or https://',
    }),
  http_method: z.enum(['GET', 'POST', 'PUT', 'PATCH', 'DELETE']),
  expected_status_code: z.coerce.number().int().min(100).max(599),
  interval_seconds: z.coerce.number().int().min(30).max(3600),
  timeout_seconds: z.coerce.number().int().min(1).max(30),
  failure_threshold: z.coerce.number().int().min(1).max(10),
  tag: z.string().max(64).optional().or(z.literal('')),
  auth_type: z.enum(['NONE', 'BEARER']),
  auth_secret: z.string().max(4096).optional().or(z.literal('')),
  request_body: z.string().max(16384).optional().or(z.literal('')),
  ssl_monitor_enabled: z.boolean().default(true),
  validation_type: z.enum(['none', 'contains_text', 'json_path_exists', 'json_path_equals']),
  validation_value: z.string().max(255).optional().or(z.literal('')),
  validation_expected: z.string().max(255).optional().or(z.literal('')),
});

export default function MonitorForm({
  initialData = null,
  onSubmit,
  submitting = false,
  submitLabel = 'Save monitor',
}) {
  const isEdit = Boolean(initialData);
  const [headerRows, setHeaderRows] = useState([{ key: '', value: '' }]);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(monitorSchema),
    defaultValues: {
      name: initialData?.name || '',
      type: initialData?.type || 'WEBSITE',
      url: initialData?.url || '',
      http_method: initialData?.http_method || 'GET',
      expected_status_code: initialData?.expected_status_code ?? 200,
      interval_seconds: initialData?.interval_seconds ?? 60,
      timeout_seconds: initialData?.timeout_seconds ?? 10,
      failure_threshold: initialData?.failure_threshold ?? 3,
      tag: initialData?.tag || '',
      auth_type: initialData?.auth_type || 'NONE',
      auth_secret: '',
      request_body: '',
      ssl_monitor_enabled: initialData?.ssl_monitor_enabled ?? true,
      validation_type: initialData?.response_validation?.type || 'none',
      validation_value: initialData?.response_validation?.value || '',
      validation_expected: initialData?.response_validation?.expected || '',
    },
  });

  const monitorType = watch('type');
  const authType = watch('auth_type');
  const validationType = watch('validation_type');

  const submitHandler = (values) => {
    const payload = {
      name: values.name,
      type: values.type,
      url: values.url,
      http_method: values.type === 'WEBSITE' ? 'GET' : values.http_method,
      expected_status_code: values.expected_status_code,
      interval_seconds: values.interval_seconds,
      timeout_seconds: values.timeout_seconds,
      failure_threshold: values.failure_threshold,
      tag: values.tag || null,
      ssl_monitor_enabled: values.ssl_monitor_enabled,
      auth_type: values.type === 'API' ? values.auth_type : 'NONE',
    };

    if (values.type === 'API') {
      const headersObj = {};
      headerRows.forEach((row) => {
        if (row.key.trim()) headersObj[row.key.trim()] = row.value;
      });
      if (Object.keys(headersObj).length > 0) {
        payload.request_headers = headersObj;
      }
      if (values.request_body) {
        payload.request_body = values.request_body;
      }
      if (values.auth_type === 'BEARER' && values.auth_secret) {
        payload.auth_secret = values.auth_secret;
      }
      if (values.validation_type !== 'none' && values.validation_value) {
        payload.response_validation = {
          type: values.validation_type,
          value: values.validation_value,
          ...(values.validation_type === 'json_path_equals'
            ? { expected: values.validation_expected || '' }
            : {}),
        };
      } else if (isEdit) {
        payload.clear_response_validation = true;
      }
    }

    onSubmit(payload);
  };

  const inputCls =
    'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20';

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-6">
      <Card className="p-6">
        <h2 className="text-base font-semibold text-slate-900">General configuration</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700" htmlFor="mon-name">
              Monitor name
            </label>
            <input id="mon-name" className={inputCls} placeholder="Production Website" {...register('name')} />
            {errors.name && <p className="mt-1 text-xs text-rose-600">{errors.name.message}</p>}
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700" htmlFor="mon-type">
              Monitor type
            </label>
            <select id="mon-type" className={inputCls} {...register('type')}>
              <option value="WEBSITE">Website</option>
              <option value="API">REST API Endpoint</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700" htmlFor="mon-url">
              Target URL
            </label>
            <input
              id="mon-url"
              className={inputCls}
              placeholder="https://example.com/health"
              {...register('url')}
            />
            {errors.url && <p className="mt-1 text-xs text-rose-600">{errors.url.message}</p>}
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Expected HTTP status</label>
            <input type="number" className={inputCls} {...register('expected_status_code')} />
            {errors.expected_status_code && (
              <p className="mt-1 text-xs text-rose-600">{errors.expected_status_code.message}</p>
            )}
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Tag / group (optional)</label>
            <input className={inputCls} placeholder="production" {...register('tag')} />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Check interval (seconds)</label>
            <select className={inputCls} {...register('interval_seconds')}>
              <option value={30}>Every 30 seconds</option>
              <option value={60}>Every 1 minute</option>
              <option value={300}>Every 5 minutes</option>
              <option value={900}>Every 15 minutes</option>
              <option value={3600}>Every 1 hour</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Timeout (s)</label>
              <input type="number" min={1} max={30} className={inputCls} {...register('timeout_seconds')} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Failure threshold</label>
              <input type="number" min={1} max={10} className={inputCls} {...register('failure_threshold')} />
            </div>
          </div>

          <div className="sm:col-span-2">
            <label className="inline-flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" className="rounded border-slate-300" {...register('ssl_monitor_enabled')} />
              Enable SSL/TLS certificate expiry monitoring (for HTTPS targets)
            </label>
          </div>
        </div>
      </Card>

      {monitorType === 'API' && (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900">API request &amp; validation</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">HTTP method</label>
              <select className={inputCls} {...register('http_method')}>
                <option value="GET">GET</option>
                <option value="POST">POST</option>
                <option value="PUT">PUT</option>
                <option value="PATCH">PATCH</option>
                <option value="DELETE">DELETE</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Authentication</label>
              <select className={inputCls} {...register('auth_type')}>
                <option value="NONE">None</option>
                <option value="BEARER">Bearer Token</option>
              </select>
            </div>

            {authType === 'BEARER' && (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Bearer token {isEdit && initialData?.has_auth_secret && '(leave blank to keep existing)'}
                </label>
                <input
                  type="password"
                  className={inputCls}
                  placeholder="Encrypted at rest — never returned to UI"
                  {...register('auth_secret')}
                />
              </div>
            )}

            <div className="sm:col-span-2">
              <div className="mb-2 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Custom request headers {isEdit && initialData?.header_names?.length > 0 && `(existing: ${initialData.header_names.join(', ')})`}
                </label>
                <button
                  type="button"
                  onClick={() => setHeaderRows((rows) => [...rows, { key: '', value: '' }])}
                  className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline"
                >
                  <Plus className="h-3.5 w-3.5" /> Add header
                </button>
              </div>
              <div className="space-y-2">
                {headerRows.map((row, idx) => (
                  <div key={idx} className="flex gap-2">
                    <input
                      placeholder="Header name"
                      className={inputCls}
                      value={row.key}
                      onChange={(e) => {
                        const next = [...headerRows];
                        next[idx].key = e.target.value;
                        setHeaderRows(next);
                      }}
                    />
                    <input
                      placeholder="Header value"
                      type="password"
                      className={inputCls}
                      value={row.value}
                      onChange={(e) => {
                        const next = [...headerRows];
                        next[idx].value = e.target.value;
                        setHeaderRows(next);
                      }}
                    />
                    <button
                      type="button"
                      onClick={() => setHeaderRows((rows) => rows.filter((_, i) => i !== idx))}
                      className="rounded-lg border border-slate-200 px-2.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Request body (optional JSON or text)
              </label>
              <textarea
                rows={3}
                className={`${inputCls} font-mono text-xs`}
                placeholder='{"check": "health"}'
                {...register('request_body')}
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Response validation</label>
              <select className={inputCls} {...register('validation_type')}>
                <option value="none">Status code only</option>
                <option value="contains_text">Body contains text</option>
                <option value="json_path_exists">JSON field exists</option>
                <option value="json_path_equals">JSON field equals value</option>
              </select>
            </div>

            {validationType !== 'none' && (
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  {validationType === 'contains_text' ? 'Expected substring' : 'JSON dotted path'}
                </label>
                <input
                  className={inputCls}
                  placeholder={validationType === 'contains_text' ? 'healthy' : 'data.status'}
                  {...register('validation_value')}
                />
              </div>
            )}

            {validationType === 'json_path_equals' && (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700">Expected value</label>
                <input className={inputCls} placeholder="ok" {...register('validation_expected')} />
              </div>
            )}
          </div>
        </Card>
      )}

      <div className="flex justify-end">
        <Button type="submit" loading={submitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
