# 🇮🇳 Indian Freelance Marketplace

[![Next.js](https://img.shields.io/badge/Next.js-16.0.4-black?style=for-the-badge&logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.0.0-61DAFB?style=for-the-badge&logo=react)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6?style=for-the-badge&logo=typescript)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4.0-38B2AC?style=for-the-badge&logo=tailwind-css)](https://tailwindcss.com/)
[![Django](https://img.shields.io/badge/Django-REST_Framework-092E20?style=for-the-badge&logo=django)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Full_Text_Search-4169E1?style=for-the-badge&logo=postgresql)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

A high-performance, full-stack freelancing platform tailored for the Indian gig economy. Connecting skilled freelancers with clients, featuring AI-driven job recommendation scoring, team collaboration, direct messaging with media sharing, and structured project milestone delivery.

---

## 🚀 Key Features

### 👤 Role-Based Profiles & Credibility
- **Dual Role Accounts**: Seamless client and freelancer profiles with dedicated dashboards.
- **Credibility Scoring**: Dynamic freelancer credibility algorithm ($0-100$ scale) calculated based on reviews, project completions, and rating history.
- **Rich Portfolios**: Display projects with live links, image galleries, and skill tags.

### 💼 Smart Job Marketplace
- **Categorized Search & Discovery**: Filter projects by categories, skill requirements, and budget ranges.
- **PostgreSQL Full-Text Search**: Optimized GinIndex search indexing for fast query matching on job descriptions and titles.
- **Job Attachments**: Support for PDF spec sheets, images, and document uploads.

### 🤖 AI Job Recommendation Engine
- **Intelligent Job Matching**: Custom recommendation engine (`/api/recommendations/jobs/`) matching freelancers to top jobs based on skill alignment, hourly rates, and credibility scores.

### 📝 Bidding & Proposal Workflow
- **Custom Proposals**: Freelancers can submit cover letters, custom budget bids, and delivery timelines.
- **Proposal Lifecycle Management**: Real-time status transitions (`Pending`, `Accepted`, `Rejected`).

### 👥 Team & Agency Collaboration
- **Job Teams**: Form collaborative teams/agencies for multi-freelancer projects and enterprise task delegation.

### 💬 Direct Messaging & Chat
- **In-App Messaging**: Real-time communication channels between clients and freelancers for ongoing conversations.
- **File Sharing**: Attachment upload capabilities built directly into message threads.

### 📦 Work Submission & Tipping System
- **Deliverable Submissions**: Dedicated submission portal supporting project files, links, and detailed completion notes.
- **Client Reviews & Ratings**: Post-project rating system updating freelancer credibility scores.
- **Direct Tipping**: Clients can send financial bonuses/tips directly to freelancers upon project delivery.

---

## 🛠️ Tech Stack & Architecture

### **Frontend**
- **Framework**: Next.js 16 (App Router) & React 19
- **Language**: TypeScript
- **Styling**: Tailwind CSS v4, PostCSS, Cormorant Garamond & Poppins fonts
- **Animations**: Framer Motion & AOS (Animate On Scroll)
- **State & Auth**: NextAuth, React Context API
- **Icons & UI**: Lucide React & React Icons
- **Database Client**: Prisma ORM

### **Backend**
- **Framework**: Django REST Framework (DRF)
- **Language**: Python 3.10+
- **Database**: PostgreSQL (with `SearchVectorField` & `GinIndex`)
- **Authentication**: Token-Based Authentication & Django Auth
- **Media Storage**: Cloudinary / Django File Storage

---

## 📁 Repository Structure

```
india-freelance/
├── backend/                  # Django REST API Backend
│   ├── api/                  # Core Django application app
│   │   ├── models.py         # Database Schemas (Jobs, Proposals, Chat, Submissions)
│   │   ├── views.py          # API ViewSets & AI recommendation logic
│   │   ├── serializers.py    # DRF Serializers
│   │   ├── urls.py           # REST API endpoints & routing
│   │   └── permissions.py    # Role-based access control
│   ├── backend_project/      # Django settings and WSGI/ASGI configuration
│   └── manage.py             # Django CLI utility
│
├── frontend/                 # Next.js 16 Frontend
│   ├── app/                  # Next.js App Router (Pages, Layouts, API Routes)
│   ├── components/           # Reusable UI Components (Navbar, Cards, Modals)
│   ├── lib/                  # Auth Context, Utilities & API Services
│   ├── prisma/               # Prisma Database Schema & Migrations
│   ├── public/               # Static assets & public media
│   └── tailwind.config.js    # Design System Tokens
└── README.md                 # Project Documentation
```

---

## 🗄️ Database Architecture

| Model | Description | Key Relationships |
| :--- | :--- | :--- |
| `User` / `UserProfile` | Core authentication & client/freelancer role flags | One-to-One with Django User |
| `FreelancerProfile` | Bio, hourly rate, skills, and credibility score ($0-100$) | One-to-One with User |
| `Job` | Project postings with budget, search vector index, and status | ForeignKey to Client User, Many-to-Many Skills |
| `Proposal` | Freelancer bids with cover letter and bid amount | ForeignKey to Job & Freelancer User |
| `JobTeam` | Collaboration group assigned to multi-freelancer projects | ForeignKey to Job, Many-to-Many Freelancers |
| `Conversation` / `Message` | Direct chat messaging thread and attachment files | Many-to-Many Users, ForeignKey to Sender |
| `WorkSubmission` | Project work delivery submission with files and URLs | ForeignKey to Job & Freelancer |
| `Review` | Client ratings and written feedback | ForeignKey to Job, Client & Freelancer |
| `Tip` | Optional monetary bonus given to freelancers | ForeignKey to Job, Client & Freelancer |

---

## 📡 API Reference Overview

### **Auth & User Management**
- `POST /api/register/` - Register new Client or Freelancer user
- `POST /api/login_user/` - Authenticate user & obtain API tokens
- `GET /api/profile/` - Fetch current user's profile details

### **Job Marketplace**
- `GET /api/jobs/` - List all open job opportunities
- `POST /api/jobs/` - Create a new job listing (Client)
- `GET /api/recommendations/jobs/` - Get AI recommended jobs for current freelancer

### **Proposals & Team**
- `GET/POST /api/proposals/` - Manage job proposals & bid submissions
- `GET/POST /api/team/` - Manage project team members and agency structures

### **Messaging & Delivery**
- `GET/POST /api/conversations/` - List or start user chat conversations
- `GET/POST /api/messages/` - Send and view messages with file attachments
- `POST /api/submissions/` - Submit completed project work
- `POST /api/reviews/` - Submit client rating and feedback
- `POST /api/tips/` - Send direct tip to freelancer

---

## ⚡ Getting Started

### **Prerequisites**
- **Node.js**: v18.0.0 or higher
- **Python**: 3.10 or higher
- **PostgreSQL**: Local or hosted database instance

---

### **1. Backend Setup**

```bash
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install required dependencies
pip install django djangorestframework django-cors-headers psycopg2-binary pillow cloudinary

# Apply database migrations
python manage.py migrate

# Start the Django development server
python manage.py runserver
```

---

### **2. Frontend Setup**

```bash
# Navigate to frontend directory
cd frontend

# Install Node dependencies
npm install

# Setup environment variables (.env.local)
# Add backend API URL and NextAuth secrets

# Run Next.js development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser to view the application.

---

## 🔐 Environment Configuration

### **Backend (`backend/.env`)**
```env
SECRET_KEY=your_django_secret_key
DEBUG=True
DATABASE_URL=postgres://user:password@localhost:5432/india_freelance_db
CLOUDINARY_URL=cloudinary://api_key:api_secret@cloud_name
```

### **Frontend (`frontend/.env.local`)**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXTAUTH_SECRET=your_nextauth_secret_key
NEXTAUTH_URL=http://localhost:3000
```

---

## 🤝 Contributing

Contributions are welcome! Follow these steps to contribute:

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git checkout -b feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more details.
