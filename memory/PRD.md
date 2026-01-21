# Policy Goal-Tree Wizard PRD

## Original Problem Statement
Build a SaaS webapp (multi-tenant) called Policy Goal-Tree Wizard for Dutch municipalities and public organizations. The app guides policy officers step-by-step in formulating a complete goal tree from ambition → outcome → strategic goals → mechanisms → year goals → interventions → indicators, with autosave, quality checks, AI-feedback and final generation of a policy document.

## User Personas
- **Beleidsmedewerkers** (Policy Officers): Dutch government employees (35-55 years), need accessible and clear UI
- **Tenant Admins**: Organization administrators managing users and projects
- **P&C Adviseurs**: Planning & Control advisors who need structured output for budgets

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Shadcn/UI
- **Backend**: FastAPI (Python) on port 8001
- **Database**: MongoDB
- **AI**: OpenAI GPT-5.2 via Emergent LLM Key
- **PDF**: WeasyPrint for server-side generation

## What's Been Implemented

### V1.0-V4.0 (Previous Releases)
- Full MVP with 10-step wizard, AI Coach/Validator, PDF/JSON export
- Open Points module with filtering
- Step completion tracking ("Stap Afronden")
- PDF export never blocked

### V5.0 (P&C Integration - Fase 1) - January 21, 2026
- **Referentiestructuur Seeddata**: "Gemeente NL - basis" met 5 domeinen, 22 beleidsvelden, 6 afdelingen, 10 teams, 6 programma's, 8 subprogramma's
- **Admin API voor referentiedata**: Full CRUD voor domains, policy_fields, departments, teams, programs, subprograms
- **Stap A uitgebreid met P&C metadata**: Cascading dropdowns voor domein, beleidsveld, afdeling, team, programma, subprogramma
- **P&C Alignment Status tracking**: Automatische "complete"/"incomplete" status met visuele banner
- **PDF export uitgebreid**: Hoofdstuk 2 "Gemeentelijke Context (P&C)"

### V6.0 (P&C Integration - Fase 2) - January 21, 2026
- **Admin UI Pagina** (`/admin`): Volledige CRUD interface voor referentiedata beheer
  - **Header**: Terug-knop, titel, Vernieuwen en Seeddata Laden knoppen
  - **Stats Bar**: 6 gekleurde kaarten met tellingen (domeinen, beleidsvelden, afdelingen, teams, programma's, subprogramma's)
  - **6 Tabs**: Domeinen, Beleidsvelden, Afdelingen, Teams, Programmas, Subprogrammas
  - **Per tab**:
    - Toevoegen formulier met relevante velden
    - Cascade filters waar van toepassing (domein→beleidsvelden, afdeling→teams, programma→subprogrammas)
    - Lijst met items inclusief badges en verwijder-knop
    - Bevestigingsdialoog bij verwijderen
- **Dashboard link**: Settings-knop (tandwiel) toegevoegd in header naast uitlog-knop
- **Route**: `/admin` toegevoegd aan React Router

## API Endpoints (V6)

### Authentication
- POST /api/auth/register
- POST /api/auth/login
- GET /api/auth/me

### Projects
- POST/GET /api/projects
- GET/PATCH/DELETE /api/projects/{id}
- GET /api/projects/{id}/pc-status

### Admin P&C Reference Data
- GET/POST/DELETE /api/admin/domains
- GET/POST/DELETE /api/admin/policy-fields (filter: ?domain_id=X)
- GET/POST/DELETE /api/admin/departments
- GET/POST/DELETE /api/admin/teams (filter: ?department_id=X)
- GET/POST/DELETE /api/admin/programs
- GET/POST/DELETE /api/admin/subprograms (filter: ?program_id=X)
- POST /api/admin/seed-data
- POST /api/admin/migrate-projects

### Wizard
- POST /api/wizard/save
- GET /api/wizard/{project_id}
- PATCH /api/wizard/{project_id}/step/{step_number}
- GET /api/wizard/hints

### Entities
- POST/GET/DELETE /api/outcomes, /api/strategic-goals, /api/mechanisms
- POST/GET/DELETE /api/year-goals, /api/interventions, /api/indicators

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
- GET /api/export/{project_id}/pdf (NEVER blocked)
- GET /api/export/{project_id}/readiness

## Data Models (V6)

### Core Entities
- User, Project (with P&C metadata + pc_alignment_status)
- Outcome, StrategicGoal, Mechanism, YearGoal, Intervention, Indicator

### P&C Reference Tables
- Domain, PolicyField, Department, Team, Program, SubProgram

### Validation & Open Points
- OpenPoint, ValidationRun

## Definition of Done ✅
- [x] Complete 10-step wizard with AI Coach/Validator
- [x] PDF/JSON export (never blocked)
- [x] P&C referentiestructuur + seeddata
- [x] Stap A met P&C metadata velden
- [x] P&C alignment status tracking
- [x] **Admin UI voor referentiedata beheer**
- [x] Backend tests: 100% (43/43 passed)
- [x] Frontend tests: 100% (20/20 Admin UI tests passed)

## Prioritized Backlog

### P0 (Next Sprint - Fase 3 P&C)
- Vertical slice: Sociaal Domein end-to-end doorwerken (alle stappen met P&C context)

### P1 (Following Sprint - Fase 4 P&C)
- **Stap L: P&C-doorvertaling**
  - AI-herschrijven naar programmatekst/jaarplan/begroting
  - Volledige P&C-validatie
  - Mapping UI
- DOCX export template (python-docx)

### P2 (Nice to have)
- User management within tenant (invite users)
- Role-based access (viewer/editor/admin)
- SSO/OIDC integration (Keycloak)
- Audit trail UI (view history)
- Version history for projects
- Template library per domein (Jeugd/Wmo/Schulden)
- BBV-taakvelden als optionele module

## Test Accounts
- Email: test@gemeente.nl
- Password: test123
- Existing project ID: 35d80c4f-8a4b-4902-a1b3-cbc301380b85 (P&C complete)

## Test Reports
- /app/test_reports/iteration_6.json (latest - Admin UI 100% pass)
- /app/test_reports/iteration_5.json (P&C APIs 100% pass)
- /app/tests/test_backend_api.py
- /app/tests/test_pc_features.py

## Frontend Routes
- `/login` - Login pagina
- `/register` - Registratie pagina
- `/dashboard` - Project overzicht
- `/wizard/:projectId` - 10-staps wizard
- `/admin` - P&C Referentiedata Beheer (NEW)

## P&C Seeddata Summary
Reference data "Gemeente NL - basis" per tenant:
- **5 Domeinen**: Sociaal Domein, Fysiek Domein, Veiligheid, Bedrijfsvoering, Bestuur & Dienstverlening
- **22 Beleidsvelden**: Jeugd, Wmo, Schulddienstverlening, etc.
- **6 Afdelingen**: Afdeling Sociaal, Afdeling Ruimte, etc.
- **10 Teams**: Team Jeugd, Team Wmo, Team Schuldhulp, etc.
- **6 Programma's**: P01-P06
- **8 Subprogramma's**: Deelprogramma's per programma
