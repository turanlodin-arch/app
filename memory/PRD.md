# Policy Goal-Tree Wizard PRD

## Original Problem Statement
Build a SaaS webapp (multi-tenant) called Policy Goal-Tree Wizard for Dutch municipalities and public organizations. The app guides policy officers step-by-step in formulating a complete goal tree from ambition → outcome → strategic goals → mechanisms → year goals → interventions → indicators, with autosave, quality checks, AI-feedback and final generation of a policy document.

## User Personas
- **Beleidsmedewerkers** (Policy Officers): Dutch government employees (35-55 years), need accessible and clear UI
- **Tenant Admins**: Organization administrators managing users and projects

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Shadcn/UI
- **Backend**: FastAPI (Python) on port 8001
- **Database**: MongoDB
- **AI**: OpenAI GPT-5.2 via Emergent LLM Key
- **PDF**: WeasyPrint for server-side generation

## What's Been Implemented

### V1.0 (Initial MVP) - January 20, 2026
- Basic authentication (JWT)
- Project CRUD operations
- Wizard with steps A-E (Context, Ambitie, Outcomes, Strategic Goals, Generate)
- Basic AI feedback
- JSON export
- Multi-tenant data isolation

### V2.0 (Refinement Release) - January 20, 2026
- AI Coach + AI Validator separation per step with tabbed UI
- Open Points module (Step J) for resolving validation issues
- Professional PDF export via WeasyPrint
- Export readiness check blocking on BLOKKADE or HIGH open points
- ValidationRun storage for audit trail
- Step completeness indicators (OK/WAARSCHUWING/BLOKKADE badges)
- Autosave indicator with timestamp
- Inline hints with example text per field
- Rewrite suggestions with 1-click apply
- AI audit logging (metadata only)

### V3.0 (Full Wizard Implementation) - January 20, 2026
- **Step E: Mechanismen** - Why does the strategy work? Causality, assumptions, risks
- **Step F: Jaardoelen** - Concrete yearly goals with year selection
- **Step G: Interventies** - Activities linked to year goals (owner, timeline, budget)
- **Step H: Indicatoren** - Output/outcome/financial indicators with full metadata
- Complete 10-step wizard navigation (A through J)
- All steps B-H have AI Coach + AI Validator support
- Full CRUD for all new entities

## API Endpoints (V3)

### Authentication
- POST /api/auth/register
- POST /api/auth/login
- GET /api/auth/me

### Projects
- POST/GET /api/projects
- GET/PATCH/DELETE /api/projects/{id}

### Wizard
- POST /api/wizard/save
- GET /api/wizard/{project_id}
- PATCH /api/wizard/{project_id}/step/{step_number}
- GET /api/wizard/hints

### Entities
- POST/GET /api/outcomes
- DELETE /api/outcomes/{id}
- POST/GET /api/strategic-goals/{outcome_id}
- DELETE /api/strategic-goals/{id}
- POST/GET /api/mechanisms/{strategic_goal_id}
- DELETE /api/mechanisms/{id}
- POST/GET /api/year-goals/{strategic_goal_id}
- DELETE /api/year-goals/{id}
- POST/GET /api/interventions/{year_goal_id}
- DELETE /api/interventions/{id}
- POST/GET /api/indicators/{year_goal_id}
- DELETE /api/indicators/{id}

### AI
- POST /api/ai/coach
- POST /api/ai/validate
- POST /api/ai/generate

### Open Points & Validation
- GET /api/open-points/{project_id}
- PATCH /api/open-points/{point_id}
- GET /api/validation-runs/{project_id}

### Export
- GET /api/export/{project_id}/json
- GET /api/export/{project_id}/pdf
- GET /api/export/{project_id}/readiness

## Data Models

### Core Entities
- User (id, email, name, organization, tenant_id, role)
- Project (id, tenant_id, owner_id, titel, domein, periode, doelgroepen, probleemschets, status, step_statuses)
- Outcome (id, project_id, statement, doelgroep, termijn)
- StrategicGoal (id, outcome_id, statement)
- Mechanism (id, strategic_goal_id, statement, assumptions, risks)
- YearGoal (id, strategic_goal_id, statement, year)
- Intervention (id, year_goal_id, statement, owner, timeline, budget_tag)
- Indicator (id, year_goal_id, indicator_type, definition, unit, source, frequency, owner)

### Validation & Open Points
- OpenPoint (id, project_id, step_key, title, question, severity, status, resolution_text)
- ValidationRun (id, project_id, step_key, score, label, issues, open_points)

## Definition of Done ✅
- [x] Elke stap B-H: coach + validator werkt en is zichtbaar in UI
- [x] Stap J: open punten kunnen worden opgelost
- [x] Export: blokkeert correct bij BLOKKADE/HIGH
- [x] PDF: professionele opmaak met titelpagina, TOC, 7 hoofdstukken
- [x] Multi-tenant + audit trail intact
- [x] Backend tests: 100% (38/38 passed)
- [x] Frontend tests: 100%

## Prioritized Backlog

### P1 (Important)
- DOCX export template (python-docx)
- User management within tenant (invite users)
- Role-based access (viewer/editor/admin)
- Data retention settings

### P2 (Nice to have)
- SSO/OIDC integration (Keycloak)
- Audit trail UI (view history)
- Version history for projects
- Collaboration features (comments, co-editing)
- Template library per domein (Jeugd/Wmo/Schulden)

## Test Accounts
- Email: test@gemeente.nl
- Password: test123
