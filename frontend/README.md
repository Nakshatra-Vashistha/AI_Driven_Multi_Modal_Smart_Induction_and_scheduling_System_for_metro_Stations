# AI-Powered Metro Fleet Optimization Hub

A comprehensive real-time AI-driven metro scheduling and fleet management system for Kochi Metro, built for Smart India Hackathon 2025.

## 🚀 Features

- **Real-time Fleet Monitoring**: Live dashboard with operational status, maintenance tracking, and health metrics
- **AI-Powered Scheduling**: Intelligent train scheduling using PSO (Particle Swarm Optimization) and GA (Genetic Algorithm)
- **LLM Strategic Analysis**: AI-generated insights and strategic recommendations
- **Scenario Simulation**: What-if analysis for different operational configurations
- **Feedback System**: Reinforcement learning integration for continuous improvement
- **Multi-theme Support**: Light, dark, and high-contrast accessibility modes
- **Responsive Design**: Professional UI optimized for desktop and mobile

## 🏗️ Project Structure

\`\`\`
frontend/
├── app/
│   ├── layout.tsx              # Root layout with theme provider
│   ├── page.tsx                # Main dashboard page
│   └── globals.css             # Global styles with metro theme
├── components/
│   ├── metro-dashboard.tsx     # Main dashboard component
│   ├── scenario-simulator.tsx  # What-if analysis tool
│   ├── feedback-panel.tsx      # RL feedback interface
│   ├── theme-provider.tsx      # Theme context provider
│   ├── toaster.tsx            # Toast notification system
│   └── ui/                    # Reusable UI components
│       ├── button.tsx
│       ├── card.tsx
│       ├── badge.tsx
│       ├── progress.tsx
│       ├── slider.tsx
│       ├── switch.tsx
│       ├── skeleton.tsx
│       ├── toast.tsx
│       ├── collapsible.tsx
│       └── ...
├── lib/
│   ├── api.ts                 # Backend API integration
│   └── utils.ts               # Utility functions
├── hooks/
│   ├── use-toast.ts           # Toast notification hook
│   └── use-mobile.tsx         # Mobile detection hook
├── .env.local                 # Environment variables
├── package.json               # Dependencies and scripts
└── README.md                  # This file
\`\`\`

## 🛠️ Setup Instructions

### Prerequisites

- Node.js 18+ installed
- Python 3.8+ (for backend)
- Git

### Frontend Setup

1. **Clone and navigate to frontend directory**:
   \`\`\`bash
   cd "D:\A - SIH2025\frontend"
   \`\`\`

2. **Install dependencies**:
   \`\`\`bash
   npm install
   \`\`\`

3. **Configure environment variables**:
   Create `.env.local` file:
   \`\`\`env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   \`\`\`

4. **Start development server**:
   \`\`\`bash
   npm run dev
   \`\`\`

   The frontend will be available at `http://localhost:3000`

### Backend Setup (Required for full functionality)

1. **Navigate to backend directory**:
   \`\`\`bash
   cd "D:\A - SIH2025\backend"
   \`\`\`

2. **Create virtual environment**:
   \`\`\`bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   \`\`\`

3. **Install Python dependencies**:
   \`\`\`bash
   pip install -r requirements.txt
   \`\`\`

4. **Start FastAPI server**:
   \`\`\`bash
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   \`\`\`

   The backend API will be available at `http://localhost:8000`

### Full System Commands

**Terminal 1 (Backend)**:
\`\`\`bash
cd "D:\A - SIH2025\backend"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
\`\`\`

**Terminal 2 (Frontend)**:
\`\`\`bash
cd "D:\A - SIH2025\frontend"
npm run dev
\`\`\`

## 🔧 Backend Integration

The frontend is designed to work seamlessly with your FastAPI backend structure:

### API Endpoints Used:
- `POST /api/schedule/generate` - Generate optimized schedules
- `GET /api/status` - System status and health
- `POST /api/feedback` - Submit reinforcement learning feedback
- `POST /api/simulate` - Run scenario simulations
- `GET /api/schedule/dates` - Available schedule dates

### Backend Structure Compatibility:
\`\`\`
backend/
├── app/
│   ├── main.py                 # FastAPI app initialization
│   └── api/endpoints/
│       ├── schedule.py         # Schedule generation endpoint
│       ├── feedback.py         # RL feedback endpoint
│       └── simulate.py         # Scenario simulation endpoint
├── core/
│   ├── agents/train_agent.py   # Train agent properties
│   ├── models/swarm_model.py   # Mesa swarm model
│   ├── optimization/           # PSO/GA optimization
│   └── schemas/               # Pydantic models
└── ml/
    ├── rl/                    # Reinforcement learning
    └── llm_orchestrator/      # LLM integration
\`\`\`

## 🎨 Theme System

The application supports multiple themes:

- **Light Mode**: Clean white background with Kochi Metro green accents
- **Dark Mode**: Dark background with teal accents and minimal glow
- **System**: Automatically follows system preference
- **High Contrast**: Accessibility-focused with bold colors

## 📱 Features Overview

### Dashboard
- Real-time fleet metrics (Total, Operational, Maintenance, Health)
- AI optimization results with LLM insights
- Interactive configuration controls
- Fleet health overview with risk distribution
- Scheduled train details with utility scores

### Scenarios
- What-if analysis tool
- Parameter adjustment sliders
- Scenario comparison
- Impact visualization

### Feedback
- Reinforcement learning feedback interface
- Performance rating system
- Issue reporting with categorization
- Continuous improvement tracking

### Analytics
- Performance metrics and trends
- System uptime monitoring
- Passenger statistics
- Export capabilities

## 🚀 Production Deployment

### Build for Production:
\`\`\`bash
npm run build
npm start
\`\`\`

### Environment Variables for Production:
\`\`\`env
NEXT_PUBLIC_API_URL=https://your-backend-domain.com
\`\`\`

## 🤝 Team & Credits

**Developed by Team RailSync**  
Smart India Hackathon 2025

**Project**: AI-Powered Metro Fleet Optimization Hub  
**Client**: Kochi Metro Rail Limited  
**Technology Stack**: Next.js, React, TypeScript, Tailwind CSS, FastAPI, Python

## 📄 License

This project is developed for Smart India Hackathon 2025 and is intended for educational and competition purposes.

---

**Note**: Ensure both frontend and backend servers are running for full functionality. The frontend will show cached/demo data if the backend is unavailable.
\`\`\`

```env file="" isHidden
