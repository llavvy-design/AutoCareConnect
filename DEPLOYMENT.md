# Deployment Guide

This guide explains how to deploy AutoCare Connect using **Render** for the Django backend and PostgreSQL database, and **Vercel** for the React/Vite frontend.

It is written as a reusable deployment procedure. Replace the placeholders with the values from the hosting accounts used for your own deployment. Do not copy private credentials into this document or commit them to Git.

## Table of Contents

- [Deployment Architecture](#deployment-architecture)
- [Prerequisites](#prerequisites)
- [Prepare the Repository](#prepare-the-repository)
- [Create a PostgreSQL Database](#create-a-postgresql-database)
- [Deploy the Backend to Render](#deploy-the-backend-to-render)
- [Configure Backend Environment Variables](#configure-backend-environment-variables)
- [Deploy the Frontend to Vercel](#deploy-the-frontend-to-vercel)
- [Configure Frontend-to-Backend Connectivity](#configure-frontend-to-backend-connectivity)
- [Database Migrations and Initial Data](#database-migrations-and-initial-data)
- [M-Pesa Configuration](#m-pesa-configuration)
- [Post-Deployment Verification](#post-deployment-verification)
- [Operational Considerations](#operational-considerations)
- [Updating the Application](#updating-the-application)
- [Troubleshooting](#troubleshooting)
- [Deployment Checklist](#deployment-checklist)

## Deployment Architecture

```mermaid
flowchart TD
    USER[Application Users] --> VERCEL[Vercel: React + Vite]
    VERCEL -->|HTTPS requests| RENDER[Render: Django + DRF + Gunicorn]
    RENDER --> DB[(Managed PostgreSQL)]
    RENDER <-->|STK Push and callbacks| DARAJA[Safaricom Daraja]
```

## Prerequisites

Before deployment, ensure that you have:

- A GitHub repository containing the project.
- A Render account.
- A Vercel account.
- A working local Python and Node.js development environment.
- A PostgreSQL database plan suitable for the intended use.
- Daraja developer access if payment integration is to be configured.
- A tested application build.

Review the hosting providers' current pricing, resource limits, data-retention terms, and free-tier expiry conditions before selecting a plan.

## Prepare the Repository

1. Push the tested project to GitHub.
2. Confirm that the backend requirements file is present at `backend/requirements.txt`.
3. Confirm that the frontend package manifest is present at `frontend/package.json`.
4. Confirm that environment example files are present.
5. Confirm that real `.env` files, database dumps, local databases, credentials, and temporary files are excluded from version control.
6. Run backend checks and tests.
7. Run frontend lint and build.

Example local checks:

```powershell
backend\.venv\Scripts\python.exe backend\manage.py check
backend\.venv\Scripts\python.exe backend\manage.py test
```

From the frontend directory:

```powershell
npm.cmd run lint
npm.cmd run build
```

## Create a PostgreSQL Database

1. Sign in to the database hosting provider.
2. Create a PostgreSQL database.
3. Select a region compatible with the backend service region where possible.
4. Copy the database's **internal/private connection URL** for use by the backend when both services share a provider network.
5. Store the connection URL securely. It contains credentials.
6. Review the database plan's storage, backup, retention, and expiry conditions.

Use the external connection URL only for trusted administrative tasks from outside the provider network. Never publish or commit either connection URL.

## Deploy the Backend to Render

Create a new Render Web Service and connect the GitHub repository.

Use the following settings as a starting point:

| Setting | Value |
|---|---|
| Runtime | Python |
| Branch | `<your-deployment-branch>` |
| Root directory | `backend` |
| Build command | `pip install -r requirements.txt && python manage.py collectstatic --noinput` |
| Start command | `python manage.py migrate --noinput && gunicorn config.wsgi:application` |

The start command above applies migrations before starting Gunicorn. For a larger production system, consider a separate release/pre-deploy migration step if the hosting plan supports it.

After creating the service, note its assigned public backend URL:

`https://<your-backend-service>.onrender.com`

Use the actual URL assigned by the provider.

## Configure Backend Environment Variables

Add backend environment variables through the hosting provider's secure environment-variable settings. Do not put real values in Git or this guide.

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Private Django cryptographic key |
| `DJANGO_DEBUG` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Backend hostname(s), comma-separated |
| `DATABASE_URL` | PostgreSQL connection URL |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origin(s) |
| `CSRF_TRUSTED_ORIGINS` | Trusted frontend origin(s), where required |
| `DJANGO_SECURE_SSL_REDIRECT` | Enable HTTPS redirection in production |
| `DJANGO_SESSION_COOKIE_SECURE` | Secure session-cookie setting |
| `DJANGO_CSRF_COOKIE_SECURE` | Secure CSRF-cookie setting |
| `DJANGO_SECURE_HSTS_SECONDS` | HSTS duration |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | HSTS subdomain policy |
| `DJANGO_SECURE_HSTS_PRELOAD` | HSTS preload policy |
| `MPESA_ENVIRONMENT` | Daraja environment selection |
| `MPESA_CONSUMER_KEY` | Daraja consumer key |
| `MPESA_CONSUMER_SECRET` | Daraja consumer secret |
| `MPESA_SHORTCODE` | Daraja business shortcode |
| `MPESA_PASSKEY` | Daraja passkey |
| `MPESA_CALLBACK_URL` | Public HTTPS callback endpoint |
| `MPESA_ACCOUNT_REFERENCE` | Payment account reference |
| `MPESA_TRANSACTION_DESC` | Payment transaction description |
| `MPESA_DEMO_CALLBACK_TOKEN` | Sandbox demo callback guard token; leave empty in production |

Use a newly generated secret key for each production environment. Do not enable HSTS subdomain inclusion or preload unless all affected subdomains have been checked and the decision is deliberate.

## Deploy the Frontend to Vercel

1. Sign in to Vercel.
2. Import the GitHub repository.
3. Select the frontend directory as the project root.
4. Select the Vite framework preset.
5. Configure the build settings.

| Setting | Value |
|---|---|
| Framework preset | Vite |
| Root directory | `frontend` |
| Build command | `npm run build` |
| Output directory | `dist` |
| Install command | `npm install` |

Add the frontend environment variable:

```env
VITE_API_BASE_URL=https://<your-backend-service>.onrender.com/api/
```

Replace the placeholder with the actual backend URL. Deploy the project and note the frontend URL assigned by Vercel:

`https://<your-frontend-project>.vercel.app`

Vite environment variables are embedded in the frontend build. Never place database credentials, Django secrets, or Daraja private credentials in frontend variables.

## Configure Frontend-to-Backend Connectivity

The backend must allow the deployed frontend origin.

Configure the backend environment variables with the exact frontend origin:

```env
CORS_ALLOWED_ORIGINS=https://<your-frontend-project>.vercel.app
CSRF_TRUSTED_ORIGINS=https://<your-frontend-project>.vercel.app
```

Use only the scheme and hostname in these origin values; do not append `/api/` or another path.

If a custom domain is added, update the relevant allowed-host, CORS, and CSRF settings. Redeploy the backend after changing its environment variables. Redeploy the frontend after changing `VITE_API_BASE_URL`.

## Database Migrations and Initial Data

The production database must have the required Django schema and any necessary initial application data.

1. Configure `DATABASE_URL` securely on the backend service.
2. Apply migrations to the production database.
3. Create an administrator account using a secure, supported administrative procedure.
4. Create any required application groups, such as `Workshop Staff`.
5. Add the required service catalogue records through Django admin or a reviewed data migration/fixture procedure.
6. Verify the records through the relevant API endpoint.

Do not assume that deploying the code automatically creates all application catalogue records. Do not load a local development database wholesale into production.

If using a fixture, inspect it first and ensure it contains only intended reference data—not customer records, passwords, tokens, or other private data.

## M-Pesa Configuration

The application integrates with Safaricom Daraja STK Push.

The callback endpoint follows this pattern:

```text
https://<your-backend-service>.onrender.com/api/payments/callback/
```

Before enabling live payments:

1. Obtain the appropriate production Daraja credentials and business configuration.
2. Set the production environment variables on the backend only.
3. Configure the public HTTPS callback URL with the payment provider as required.
4. Verify callback reachability.
5. Perform authorized production verification.
6. Confirm that payment reconciliation checks work as intended.

The sandbox demo callback is for controlled demonstrations only. Keep its demo token empty in production and do not use it to process real payments.

A callback result alone must not be treated as proof of payment. Confirm that provider verification, receipt, amount, phone-number, and duplicate-receipt checks are enforced.

## Post-Deployment Verification

Verify each area in the deployed environment.

### Availability and connectivity
- Backend service starts successfully.
- API root responds.
- Frontend loads.
- Frontend can communicate with the backend.
- CORS and CSRF settings are correct.
- Static files load correctly.

### Customer features
- Registration and login.
- Profile retrieval and updates.
- Vehicle creation and management.
- Service catalogue display.
- Booking creation and retrieval.
- Estimate decision.
- Payment information display.
- Service progress tracking.

### Workshop features
- Workshop staff account and group permissions.
- Workshop login.
- Booking management.
- Estimate creation and updates.
- Payment status visibility.
- Service progress updates.
- Payment gate before repair progression.

### Payments
- Sandbox tests completed.
- Production credentials configured, if live payments are required.
- Callback delivery verified.
- Payment reconciliation verified.
- Duplicate receipt protection verified.
- Failed and cancelled payment handling verified.

Use test accounts and non-sensitive test data. Do not use real customer funds for unapproved testing.

## Operational Considerations

### Database backups
Set up a backup schedule appropriate to the data and hosting plan. Confirm that backups can be restored. Check provider retention and expiry terms, especially when using trial or free resources.

### Uploaded media
WhiteNoise serves collected static files; it is not a durable storage service for user-uploaded media. Configure an appropriate persistent disk or object-storage provider for profile photos and other uploaded files. Verify upload and retrieval after redeployment.

### Free hosting plans
Free hosting plans may have cold starts, limited CPU and memory, storage limits, usage restrictions, or expiry dates. Review the provider's current terms and plan for continuity before using such resources for important data.

### Secrets
Rotate credentials if they are exposed. Keep database URLs, Django secret keys, and payment-provider credentials in secure environment-variable settings.

## Updating the Application

For each update:

1. Make changes locally.
2. Run backend checks and tests.
3. Run frontend lint and build.
4. Review the Git diff.
5. Stage only intended files.
6. Commit with a descriptive message.
7. Push to the deployment branch.
8. Monitor the hosting provider's build and runtime logs.
9. Verify the affected production workflow.

Avoid staging temporary backups, database files, archives, diagnostic scripts, generated static files, or local environment files.

## Troubleshooting

| Symptom | Areas to check |
|---|---|
| Backend build fails | Python version, requirements file, build logs |
| Backend fails to start | Start command, WSGI module, environment variables, runtime logs |
| Database connection error | `DATABASE_URL`, database availability, network access, SSL requirements |
| API returns an empty catalogue | Confirm production catalogue records exist in the production database |
| Frontend cannot reach API | `VITE_API_BASE_URL`, CORS settings, backend availability |
| Browser reports CORS errors | Exact frontend origin and backend CORS configuration |
| Static files are missing | `collectstatic`, WhiteNoise configuration, build logs |
| Login or CSRF errors | Allowed hosts, CSRF trusted origins, HTTPS and cookie settings |
| Payment remains pending | Callback delivery, provider verification, credentials, reconciliation logs |

## Deployment Checklist

- [ ] Source repository is up to date.
- [ ] Backend checks and tests pass.
- [ ] Frontend lint and build pass.
- [ ] PostgreSQL database is provisioned.
- [ ] Backend web service is deployed.
- [ ] Backend environment variables are configured securely.
- [ ] Database migrations are applied.
- [ ] Initial catalogue data is present.
- [ ] Frontend is deployed.
- [ ] Frontend API URL is configured.
- [ ] CORS and CSRF origins are configured.
- [ ] Customer workflows are tested.
- [ ] Workshop workflows are tested.
- [ ] Payment sandbox workflow is tested.
- [ ] Live payment configuration is verified if required.
- [ ] Database backups and restore procedure are reviewed.
- [ ] Persistent media storage is configured if uploads are used.
- [ ] Production logs and operational limitations are reviewed.
