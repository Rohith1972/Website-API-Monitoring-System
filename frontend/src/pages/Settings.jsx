import { useEffect, useState } from 'react';
import { getApiErrorMessage } from '../api/axiosClient';
import { notificationApi } from '../api/notificationApi';
import { Button, Card, Skeleton } from '../components/common/ui';
import { useToast } from '../context/ToastContext';

export default function Settings() {
  const { addToast } = useToast();
  const [form, setForm] = useState(null);
  const [secrets, setSecrets] = useState({
    telegram_bot_token: '',
    discord_webhook_url: '',
    webhook_url: '',
    webhook_secret: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    notificationApi
      .getSettings()
      .then(setForm)
      .catch((err) => addToast(getApiErrorMessage(err), 'error'));
  }, [addToast]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        email_enabled: form.email_enabled,
        email_address: form.email_address || undefined,
        telegram_enabled: form.telegram_enabled,
        telegram_chat_id: form.telegram_chat_id || undefined,
        discord_enabled: form.discord_enabled,
        webhook_enabled: form.webhook_enabled,
        notify_on_down: form.notify_on_down,
        notify_on_recovery: form.notify_on_recovery,
        notify_on_ssl_expiry: form.notify_on_ssl_expiry,
        ...(secrets.telegram_bot_token ? { telegram_bot_token: secrets.telegram_bot_token } : {}),
        ...(secrets.discord_webhook_url ? { discord_webhook_url: secrets.discord_webhook_url } : {}),
        ...(secrets.webhook_url ? { webhook_url: secrets.webhook_url } : {}),
        ...(secrets.webhook_secret ? { webhook_secret: secrets.webhook_secret } : {}),
      };
      const updated = await notificationApi.updateSettings(payload);
      setForm(updated);
      setSecrets({ telegram_bot_token: '', discord_webhook_url: '', webhook_url: '', webhook_secret: '' });
      addToast('Notification settings saved.', 'success');
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  if (!form) return <Skeleton className="h-64 w-full" />;

  const inputCls =
    'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20';

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Notification Settings</h1>
        <p className="text-sm text-slate-500">
          Configure alert channels and event preferences. Credentials are encrypted at rest.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900">Alert triggers</h2>
          <div className="mt-4 flex flex-wrap gap-6 text-sm text-slate-700">
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.notify_on_down}
                onChange={(e) => setForm({ ...form, notify_on_down: e.target.checked })}
              />
              Monitor DOWN &amp; incidents
            </label>
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.notify_on_recovery}
                onChange={(e) => setForm({ ...form, notify_on_recovery: e.target.checked })}
              />
              Recovery alerts
            </label>
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.notify_on_ssl_expiry}
                onChange={(e) => setForm({ ...form, notify_on_ssl_expiry: e.target.checked })}
              />
              SSL expiry warnings ({(form.ssl_warning_days || []).join(', ')} days)
            </label>
          </div>
        </Card>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-6">
            <label className="flex items-center justify-between">
              <span className="text-base font-semibold text-slate-900">Email (SMTP)</span>
              <input
                type="checkbox"
                checked={form.email_enabled}
                onChange={(e) => setForm({ ...form, email_enabled: e.target.checked })}
              />
            </label>
            <div className="mt-4">
              <label className="mb-1 block text-xs font-medium text-slate-700">Recipient email</label>
              <input
                type="email"
                className={inputCls}
                value={form.email_address || ''}
                onChange={(e) => setForm({ ...form, email_address: e.target.value })}
              />
            </div>
          </Card>

          <Card className="p-6">
            <label className="flex items-center justify-between">
              <span className="text-base font-semibold text-slate-900">Telegram</span>
              <input
                type="checkbox"
                checked={form.telegram_enabled}
                onChange={(e) => setForm({ ...form, telegram_enabled: e.target.checked })}
              />
            </label>
            <div className="mt-4 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Bot token {form.has_telegram_token && '(saved — leave blank to keep)'}
                </label>
                <input
                  type="password"
                  className={inputCls}
                  value={secrets.telegram_bot_token}
                  onChange={(e) => setSecrets({ ...secrets, telegram_bot_token: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Chat ID</label>
                <input
                  className={inputCls}
                  value={form.telegram_chat_id || ''}
                  onChange={(e) => setForm({ ...form, telegram_chat_id: e.target.value })}
                />
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <label className="flex items-center justify-between">
              <span className="text-base font-semibold text-slate-900">Discord Webhook</span>
              <input
                type="checkbox"
                checked={form.discord_enabled}
                onChange={(e) => setForm({ ...form, discord_enabled: e.target.checked })}
              />
            </label>
            <div className="mt-4">
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Webhook URL {form.has_discord_webhook && '(saved — leave blank to keep)'}
              </label>
              <input
                type="password"
                className={inputCls}
                value={secrets.discord_webhook_url}
                onChange={(e) => setSecrets({ ...secrets, discord_webhook_url: e.target.value })}
              />
            </div>
          </Card>

          <Card className="p-6">
            <label className="flex items-center justify-between">
              <span className="text-base font-semibold text-slate-900">Generic Webhook</span>
              <input
                type="checkbox"
                checked={form.webhook_enabled}
                onChange={(e) => setForm({ ...form, webhook_enabled: e.target.checked })}
              />
            </label>
            <div className="mt-4 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Endpoint URL {form.has_webhook_url && '(saved — leave blank to keep)'}
                </label>
                <input
                  type="password"
                  className={inputCls}
                  value={secrets.webhook_url}
                  onChange={(e) => setSecrets({ ...secrets, webhook_url: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  HMAC signing secret {form.has_webhook_secret && '(saved)'}
                </label>
                <input
                  type="password"
                  className={inputCls}
                  value={secrets.webhook_secret}
                  onChange={(e) => setSecrets({ ...secrets, webhook_secret: e.target.value })}
                />
              </div>
            </div>
          </Card>
        </div>

        <div className="flex justify-end">
          <Button type="submit" loading={saving}>
            Save notification settings
          </Button>
        </div>
      </form>
    </div>
  );
}
