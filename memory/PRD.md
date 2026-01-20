# Policy Goal-Tree Wizard PRD

## Original Problem Statement
Build a SaaS webapp (multi-tenant) called Policy Goal-Tree Wizard for Dutch municipalities and public organizations. The app guides policy officers step-by-step in formulating a complete goal tree from ambition → outcome → strategic goals → mechanisms → year goals → interventions → indicators, with autosave, quality checks, AI-feedback (wederfeedback) and final generation of a policy document.

## User Personas
- **Beleidsmedewerkers** (Policy Officers): Dutch government employees (35-55 years), professional environment, need accessible and clear UI
- **Tenant Admins**: Organization administrators managing users and projects

## Core Requirements
1. Multi-tenant architecture with tenant isolation
2. 9-step wizard for policy goal tree creation
3. AI Coach and AI Validator per step
4. Autosave functionality
5. Export to JSON and PDF
6. Dutch language interface
7. Open points workflow with resolution

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Shadcn/UI
- **Backend**: FastAPI (Python) on port 8001
- **Database**: MongoDB
- **AI**: OpenAI GPT-5.2 via Emergent LLM Key

## What's Been Implemented

### V1.0 (Initial MVP) - January 20, 2026
- Basic authentication (JWT)
- Project CRUD operations
- Wizard with steps A-E (Context, Ambitie, Outcomes, Strategic Goals, Generate)
- Basic AI feedback (single endpoint)
- JSON export
- Multi-tenant data isolation

### V2.0 (Refinement Release) - January 20, 2026
- **AI Coach + AI Validator separation** per step with tabbed UI
- **Open Points module (Step J)** for resolving validation issues
- **Professional PDF export** via WeasyPrint
- **Export readiness check** blocking on BLOKKADE or HIGH open points
- **ValidationRun storage** for audit trail
- **Step completeness indicators** (OK/WAARSCHUWING/BLOKKADE badges)
- **Autosave indicator** with timestamp
- **Inline hints** with example text per field
- **Rewrite suggestions** with 1-click apply
- **AI audit logging** (metadata only)

## API Endpoints (V2)
- Auth: /api/auth/register, /api/auth/login, /api/auth/me
- Projects: /api/projects CRUD
- Wizard: /api/wizard/save, /api/wizard/{project_id}
- Outcomes: /api/outcomes CRUD
- Strategic Goals: /api/strategic-goals CRUD
- AI: /api/ai/coach, /api/ai/validate, /api/ai/generate
- Open Points: /api/open-points/{project_id}, PATCH /api/open-points/{point_id}
- Validation Runs: /api/validation-runs/{project_id}
- Export: /api/export/{project_id}/json, /api/export/{project_id}/pdf, /api/export/{project_id}/readiness

## Prioritized Backlog

### P0 (Next Priority)
- Mechanisms step (E) implementation
- Year Goals step (F) implementation
- Interventions step (G) implementation
- Indicators step (H) implementation

### P1 (Important)
- DOCX export template
- User management within tenant
- Role-based access (viewer/editor/admin)
- Data retention settings

### P2 (Nice to have)
- SSO/OIDC integration (Keycloak)
- Audit trail UI
- Version history for projects
- Collaboration features (comments)

## Next Tasks
1. Implement full wizard steps E-H with their AI prompts
2. Add DOCX export using python-docx
3. Implement user management within tenants
4. Add data retention policy settings
5. Create acceptance test set with 10 realistic policy examples

## Test Accounts
- Email: test@gemeente.nl
- Password: test123
