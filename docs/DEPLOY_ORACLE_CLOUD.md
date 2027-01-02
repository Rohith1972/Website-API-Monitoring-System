# Deploying MonitorPulse on Oracle Cloud Always Free ($0/month)

This guide deploys all **7 Docker containers** (MySQL 8.0, Redis 7, FastAPI, Celery Monitoring Worker, Celery Aux Worker, Celery Beat, and Nginx React Frontend) **24/7 with zero sleeping** plus free automatic HTTPS via **DuckDNS + Caddy**.

---

## Step 1: Create Your Free Oracle Cloud VM

1. Sign up at [cloud.oracle.com](https://cloud.oracle.com/) (Free Tier; card is for identity verification only).
2. Go to **Compute → Instances → Create Instance**.
3. Configure:
   - **Image:** `Ubuntu 22.04` or `Ubuntu 24.04` (Minimal or standard)
   - **Shape:** `VM.Standard.A1.Flex` (**Always Free-eligible**, ARM)
     - **OCPUs:** `2` (free up to 4)
     - **Memory:** `6 GB` or `12 GB` RAM (free up to 24 GB; 6 GB is plenty for MonitorPulse)
   - **Networking:** Keep default VCN, ensure **Assign a public IPv4 address** is **ON**.
   - **SSH Keys:** Download your private key (`ssh-key-*.key`) and save it safely on Windows.
4. Click **Create** and copy the VM's **Public IP address**.

> **Capacity tip:** If `VM.Standard.A1.Flex` says *"Out of host capacity"*, try a different Availability Domain (AD-1 / AD-2 / AD-3), reduce to `2 OCPU / 6 GB`, or retry a little later.

---

## Step 2: Open Ports 80 & 443 in Oracle VCN Security List

1. On the VM details page, click your **Subnet** → **Default Security List**.
2. Click **Add Ingress Rules** and add **two** rules:
   - **HTTP:** Source CIDR `0.0.0.0/0`, IP Protocol `TCP`, Destination Port Range `80`
   - **HTTPS:** Source CIDR `0.0.0.0/0`, IP Protocol `TCP`, Destination Port Range `443`

---

## Step 3: Create Your Free Domain on DuckDNS

1. Sign in at [duckdns.org](https://www.duckdns.org/).
2. Create a subdomain (e.g., `monitorpulse-rohit`).
3. Set its **current IP** to your Oracle VM's **Public IP address** and click **update ip**.
4. Your live URL will be: `https://monitorpulse-rohit.duckdns.org`

---

## Step 4: SSH Into the VM & Install Docker + Caddy

From Windows PowerShell (replace path & IP):
```powershell
ssh -i "C:\path\to\ssh-key.key" ubuntu@YOUR_ORACLE_PUBLIC_IP
```

Run inside the Oracle Ubuntu VM:
```bash
# 1. Update packages & open Ubuntu's built-in iptables firewall for HTTP/HTTPS
sudo apt update && sudo apt upgrade -y
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save || (sudo apt install -y iptables-persistent && sudo netfilter-persistent save)

# 2. Install Docker & Docker Compose plugin
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# 3. Install Caddy (free automatic Let's Encrypt HTTPS)
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

Log out and SSH back in so Docker group permissions apply:
```bash
exit
```

---

## Step 5: Clone MonitorPulse & Configure `.env`

```bash
git clone https://github.com/Rohith1972/Website-API-Monitoring-System.git monitorpulse
cd monitorpulse
cp .env.example .env
nano .env
```

Generate **fresh production secrets** first:
```bash
python3 -c "import secrets; from cryptography.fernet import Fernet; print('JWT_SECRET_KEY=' + secrets.token_hex(32)); print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```
*(If `cryptography` isn't installed on the VM yet, run `sudo apt install -y python3-cryptography` or generate the keys on your Windows laptop.)*

Set these values in `.env`:
```env
APP_ENV=production
FRONTEND_URL=https://YOUR_SUBDOMAIN.duckdns.org
BACKEND_CORS_ORIGINS=https://YOUR_SUBDOMAIN.duckdns.org

MYSQL_DATABASE=monitorpulse
MYSQL_USER=monitorpulse_user
MYSQL_PASSWORD=YOUR_STRONG_DB_PASSWORD
MYSQL_ROOT_PASSWORD=YOUR_DIFFERENT_STRONG_ROOT_PASSWORD

JWT_SECRET_KEY=YOUR_GENERATED_64_CHAR_HEX
ENCRYPTION_KEY=YOUR_GENERATED_FERNET_KEY
COOKIE_SECURE=true
ALLOW_PRIVATE_TARGETS=false

# Brevo SMTP (300 free emails/day)
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USER=YOUR_BREVO_SMTP_LOGIN
SMTP_PASSWORD=YOUR_BREVO_SMTP_KEY
SMTP_FROM_EMAIL=YOUR_VERIFIED_SENDER_EMAIL
SMTP_USE_TLS=true

# AI Incident Analysis (Groq)
AI_PROVIDER=groq
GROQ_API_KEY=YOUR_GROQ_API_KEY
AI_MODEL_NAME=openai/gpt-oss-120b
```
Save with `Ctrl+O`, `Enter`, `Ctrl+X`.

---

## Step 6: Start MonitorPulse (Production Stack)

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

All **7 containers** should show `Up` / `healthy` (Alembic migrations run automatically on backend startup).

Verify locally on the VM:
```bash
curl http://127.0.0.1:8080/api/v1/health/ready
```
Expected: `{"status":"ready","checks":{"database":"ok","redis":"ok"}}`

---

## Step 7: Enable Free Automatic HTTPS with Caddy

Replace `YOUR_SUBDOMAIN.duckdns.org` below:
```bash
sudo tee /etc/caddy/Caddyfile > /dev/null <<'EOF'
YOUR_SUBDOMAIN.duckdns.org {
    encode gzip
    reverse_proxy 127.0.0.1:8080

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
    }
}
EOF

sudo systemctl restart caddy
sudo systemctl status caddy --no-pager
```

Open **`https://YOUR_SUBDOMAIN.duckdns.org`** in your browser! Caddy automatically obtains and renews a free TLS certificate.

---

## Updating Your App After Future GitHub Pushes

```bash
cd ~/monitorpulse
git pull origin main
docker compose -f docker-compose.prod.yml up -d --build
```
*(Your MySQL data is stored in a persistent Docker volume and survives updates.)*
