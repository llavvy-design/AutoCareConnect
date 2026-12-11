# AutoCare Connect

**AutoCare Connect** is a web-based automotive service management platform that connects vehicle owners with workshop staff. Customers can discover automotive services, manage their vehicles, request bookings, review repair estimates, make payments, and follow the progress of their vehicles. Workshop staff use a dedicated dashboard to manage bookings, estimates, payment information, and service progress.

## Table of Contents

- [Live Application](#live-application)
- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [User Roles](#user-roles)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Clone the Repository](#1-clone-the-repository)
  - [Backend Setup](#2-backend-setup)
  - [Frontend Setup](#3-frontend-setup)
- [Environment Configuration](#environment-configuration)
- [Database](#database)
- [Workshop Staff Setup](#workshop-staff-setup)
- [API Overview](#api-overview)
- [Application Workflows](#application-workflows)
- [M-Pesa Integration](#m-pesa-integration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Known Limitations](#known-limitations)
- [Security](#security)
- [Contributing](#contributing)

## Live Application

| Resource | Link |
|---|---|
| Web application | [AutoCare Connect](https://auto-care-connect-three.vercel.app) |
| Backend API | [API root](https://autocareconnect.onrender.com/api/) |
| Available services | [Services API](https://autocareconnect.onrender.com/api/services/) |
| Administration | [Django admin](https://autocareconnect.onrender.com/admin/) |
| Source code | [GitHub repository](https://github.com/llavvy-design/AutoCareConnect) |

### Deployment status

- Frontend deployed on Vercel.
- Django backend deployed on Render.
- PostgreSQL configured for production.
- The public services endpoint has been verified to return five active service records.
- Full customer and workshop end-to-end testing remains to be completed.
- Live M-Pesa processing is not confirmed; production Daraja credentials and authorized verification are required.

## Project Overview

Vehicle servicing can involve disconnected booking arrangements, unclear repair estimates, fragmented payment records, and limited visibility into repair progress. AutoCare Connect brings these activities into one application.

The platform supports a service journey from discovering a service and requesting a booking to estimate approval, payment verification, and repair tracking.

## Key Features

### Service Discovery
- Browse active automotive services.
- View service descriptions and available pricing information.
- View estimated service durations.
- Start the booking process from a service.

### Customer Accounts
- Customer registration and login.
- JWT-based authentication.
- View and update profile information.
- Profile photo upload and removal support.
- Password change support.

### Vehicle Management
- Register and manage vehicles.
- Store vehicle make, model, year, registration number, and colour.
- Associate vehicles with their registered customer.

### Service Bookings
- Create and view service bookings.
- Select a registered vehicle and requested service.
- Provide preferred appointment details and a description of the vehicle issue.

### Repair Estimates
- Workshop staff can prepare and update repair estimates.
- Estimates include labour, parts, and total costs.
- Customers can accept or reject an estimate.

### M-Pesa Payments
- Safaricom Daraja STK Push integration.
- Payment records associated with bookings.
- Callback handling and payment status retrieval.
- Provider verification and reconciliation.
- Amount, phone-number, and duplicate-receipt checks.

A callback reporting success is not sufficient by itself to mark a payment as paid. The backend performs the required verification and reconciliation checks.

### Service Progress Tracking
Customers can follow service progress through the implemented stages:

1. Booking Confirmed
2. Vehicle Received
3. Inspection in Progress
4. Estimate Prepared
5. Awaiting Customer Approval
6. Repair in Progress
7. Quality Check
8. Ready for Collection
9. Completed

### Workshop Dashboard
- View and manage customer bookings.
- Review vehicle and service details.
- Update booking status.
- Prepare and update estimates.
- View payment information.
- Update service progress.

### Contact Enquiries
Visitors can submit contact enquiries through the application.

## User Roles

**Customer**
- Manage profile and vehicles.
- Explore services and create bookings.
- Review and respond to repair estimates.
- Initiate payments and view payment information.
- Track service progress.

**Workshop Staff**
- View and manage bookings.
- Prepare and update estimates.
- View payment information.
- Update service progress.

Workshop access is controlled by backend permissions. Authorized workshop users belong to the Django `Workshop Staff` group. Django superusers are also permitted.

**Administrator**
- Access the Django administration interface.
- Manage application data and user permissions.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, CSS |
| Frontend build tool | Vite |
| Icons | Lucide React |
| HTTP client | Axios |
| Backend | Python, Django |
| API | Django REST Framework |
| Authentication | Django REST Framework Simple JWT |
| Local development database | SQLite |
| Production database | PostgreSQL |
| Database URL configuration | dj-database-url |
| PostgreSQL driver | psycopg |
| Static file serving | WhiteNoise |
| Production application server | Gunicorn |
| Payment integration | Safaricom Daraja |
| Frontend hosting | Vercel |
| Backend and database hosting | Render |

## System Architecture

```mermaid
flowchart TD
    U[Customer / Workshop Staff] --> FE[React + Vite Frontend]
    FE -->|HTTPS API requests| API[Django REST Framework API]
    API --> AUTH[Accounts and Authentication]
    API --> VEH[Vehicle Management]
    API --> SVC[Service Catalogue]
    API --> BOOK[Bookings and Estimates]
    API --> TRACK[Service Progress Tracking]
    API --> PAY[Payment Processing]
    AUTH --> DB[(PostgreSQL)]
    VEH --> DB
    SVC --> DB
    BOOK --> DB
    TRACK --> DB
    PAY --> DB
    PAY <--> MPESA[Safaricom Daraja API]
```

The frontend communicates with the backend through REST API requests. The backend handles authentication, permissions, business rules, database operations, payment processing, and service tracking.

## Project Structure

```text
AutoCareConnect/
├── backend/
│   ├── accounts/
│   ├── bookings/
│   ├── config/
│   ├── contact/
│   ├── payments/
│   ├── services/
│   ├── vehicles/
│   ├── .env.example
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── Dashboard.jsx
│   │   ├── WorkshopDashboard.jsx
│   │   └── ...
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── .gitignore
├── README.md
└── DEPLOYMENT.md
```

### Backend applications

| Application | Responsibility |
|---|---|
| `accounts` | Registration, authentication, profiles, and workshop permissions |
| `vehicles` | Customer vehicle records |
| `services` | Automotive service catalogue |
| `bookings` | Bookings, estimates, and service progress |
| `payments` | Payment records, Daraja requests, callbacks, and reconciliation |
| `contact` | Contact enquiries |
| `config` | Django project settings and URL configuration |

## Getting Started

### Prerequisites

- Python
- Node.js and npm
- Git
- Visual Studio Code or another code editor
- A modern web browser

Daraja developer access and appropriate credentials are required to configure payment integration.

### 1. Clone the Repository

```powershell
git clone https://github.com/llavvy-design/AutoCareConnect.git
cd AutoCareConnect
```

### 2. Backend Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Create the backend environment file:

```powershell
Copy-Item backend\.env.example backend\.env
```

Configure the values in `backend\.env`. Generate a Django secret key with:

```powershell
backend\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

For local development, leave `DATABASE_URL` empty to use SQLite.

Run database migrations:

```powershell
backend\.venv\Scripts\python.exe backend\manage.py migrate
```

Create an administrator account if required:

```powershell
backend\.venv\Scripts\python.exe backend\manage.py createsuperuser
```

Start the backend:

```powershell
backend\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

Local API root: `http://127.0.0.1:8000/api/`
Local administration: `http://127.0.0.1:8000/admin/`

### 3. Frontend Setup

Open another terminal from the project root:

```powershell
cd frontend
npm.cmd install
Copy-Item .env.example .env
```

Set the local API URL in `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/
```

Start the frontend development server:

```powershell
npm.cmd run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173/`.

## Environment Configuration

The backend and frontend use separate environment files. The example files document the variables required by each application:

- `backend/.env.example`
- `frontend/.env.example`

The backend configuration includes settings for the Django secret key, debug mode, allowed hosts, database URL, CORS, CSRF, HTTPS security, and optional Daraja integration.

The frontend uses `VITE_API_BASE_URL` to identify the backend API.

Never commit real `.env` files or place backend secrets, database credentials, or Daraja credentials in frontend variables.

## Database

For local development, the application uses SQLite when `DATABASE_URL` is empty.

For production, configure PostgreSQL through `DATABASE_URL`. The project uses `dj-database-url` to parse the database URL and `psycopg` to connect to PostgreSQL.

Apply migrations to the intended database before using the application.

## Workshop Staff Setup

1. Open the Django administration interface.
2. Create the staff user.
3. Create a group named `Workshop Staff` if it does not already exist.
4. Add the staff user to the group.
5. Save the changes.
6. Sign in through the workshop login interface.

## API Overview

All API routes are under `/api/`.

| Area | Base path | Functionality |
|---|---|---|
| Accounts | `/api/accounts/` | Registration, login, token refresh, profile and password management |
| Vehicles | `/api/vehicles/` | Customer vehicle management |
| Services | `/api/services/` | Public active service catalogue |
| Bookings | `/api/bookings/` | Customer bookings, workshop booking management, estimates, tracking, and progress |
| Payments | `/api/payments/` | STK Push, callbacks, payment status, and workshop payment views |
| Contact | `/api/contact/` | Public contact enquiries |

Most customer and workshop endpoints require JWT authentication. Workshop endpoints additionally enforce workshop permissions.

## Application Workflows

### Customer workflow

```mermaid
flowchart TD
    A[Register / Sign In] --> B[Manage Profile]
    B --> C[Register Vehicle]
    C --> D[Explore Services]
    D --> E[Create Booking]
    E --> F[Workshop Review and Inspection]
    F --> G[Receive Repair Estimate]
    G --> H{Customer Decision}
    H -->|Reject| I[Estimate Rejected]
    H -->|Accept| J[Initiate Payment]
    J --> K[Payment Verification]
    K --> L[Track Repair Progress]
    L --> M[Service Completed]
```

### Workshop workflow

```mermaid
flowchart TD
    A[Workshop Sign In] --> B[View Bookings]
    B --> C[Confirm Booking]
    C --> D[Receive and Inspect Vehicle]
    D --> E[Prepare Estimate]
    E --> F[Await Customer Decision]
    F --> G[Check Payment Status]
    G --> H{Payment Verified?}
    H -->|No| I[Do Not Begin Repair]
    H -->|Yes| J[Repair in Progress]
    J --> K[Quality Check]
    K --> L[Ready for Collection]
    L --> M[Complete Service]
```

Repair progression is protected by payment verification. A booking cannot advance into the repair-in-progress stage without successful payment verification.

## M-Pesa Integration

The application integrates with Safaricom Daraja using the STK Push API.

The payment initiation endpoint is:

`POST /api/payments/stk-push/`

The callback endpoint is:

`POST /api/payments/callback/`

The backend verifies payment details before marking a payment as paid. Checks include provider verification, callback result, transaction receipt, amount, phone number, and duplicate-receipt protection.

The guarded demo callback endpoint is intended for controlled sandbox demonstrations only. It must not be used as a real payment mechanism.

Live payments require valid production Daraja credentials, a correctly configured HTTPS callback, and authorized production verification.

## Testing

From the project root, run backend checks and tests:

```powershell
backend\.venv\Scripts\python.exe backend\manage.py check
backend\.venv\Scripts\python.exe backend\manage.py test
```

From the `frontend` directory, run:

```powershell
npm.cmd run lint
npm.cmd run build
```

The production-readiness test run completed with 57 backend tests passing. Frontend lint and production build also passed during those checks.

## Deployment

The application is deployed using Vercel for the frontend and Render for the backend and PostgreSQL database.

See [DEPLOYMENT.md](DEPLOYMENT.md) for deployment prerequisites, provider setup, environment-variable configuration, build and start commands, database migrations, and post-deployment checks.

## Known Limitations

- Full customer and workshop end-to-end testing on the deployed application remains pending.
- Live M-Pesa processing is not confirmed and requires production Daraja credentials and authorized verification.
- Customer profile photos currently use local Django media storage. Configure durable media storage before relying on uploaded photos in production.
- Free hosting resources may have usage limits, cold starts, or expiry conditions. Check the hosting provider's current terms and plan database backups accordingly.

## Security

- Never commit `.env` files or real credentials.
- Use a strong private Django secret key.
- Disable Django debug mode in production.
- Restrict allowed hosts, CORS origins, and trusted CSRF origins.
- Keep database and Daraja credentials on the backend.
- Use HTTPS for production traffic and payment callbacks.
- Do not treat an unverified payment callback as proof of payment.

## Contributing

1. Create a branch for your changes.
2. Make the changes and run the relevant tests.
3. Review the changes before committing.
4. Use a descriptive commit message.
5. Open a pull request or push to the appropriate project branch.

## Repository

https://github.com/llavvy-design/AutoCareConnect

**Project:** AutoCare Connect
**Frontend:** React + Vite
**Backend:** Django REST Framework
**Database:** SQLite locally; PostgreSQL in production
**Payment integration:** Safaricom Daraja M-Pesa STK Push
