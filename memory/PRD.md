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

### V4.0 (User Requested Refinements) - January 21, 2026
- **"Stap Afronden" functie**: Gebruikers kunnen elke stap (1-8) als gereed markeren met groene knop
- **"Heropenen" functie**: Afgeronde stappen kunnen worden heropend met de "Heropenen" knop
- **Open Punten filtering**: Alleen status='open' punten worden getoond; opgeloste/geaccepteerde punten zijn verborgen
- **Teller voor afgehandelde punten**: Badge toont aantal opgeloste/geaccepteerde punten
- **PDF export NOOIT geblokkeerd**: Export is altijd mogelijk, ongeacht BLOKKADE status of HIGH open punten

### V5.0 (P&C Integration - Fase 1) - January 21, 2026
- **Referentiestructuur Seeddata**: "Gemeente NL - basis" met 5 domeinen, 22 beleidsvelden, 6 afdelingen, 10 teams, 6 programma's, 8 subprogramma's
- **Admin API voor referentiedata**: Full CRUD voor domains, policy_fields, departments, teams, programs, subprograms
- **Stap A uitgebreid met P&C metadata**:
  - Domein (verplicht)
  - Beleidsveld (verplicht, cascade van domein)
  - Afdeling (verplicht)
  - Team (optioneel, cascade van afdeling)
  - Programma (verplicht)
  - Subprogramma (optioneel, cascade van programma)
  - P&C Jaar
  - Type document (begroting/jaarplan/programma/project)
- **P&C Alignment Status tracking**: `pc_alignment_status` ("complete" of "incomplete")
- **P&C Status Banner**: Groen bij compleet, geel bij incompleet met missende velden
- **Migratie bestaande projecten**: Endpoint om oude projecten te migreren met `pc_alignment_status = "incomplete"`
- **PDF export uitgebreid**: Hoofdstuk 2 "Gemeentelijke Context (P&C)" met alle P&C metadata

## API Endpoints (V5)

### Authentication
- POST /api/auth/register
- POST /api/auth/login
- GET /api/auth/me

### Projects
- POST/GET /api/projects
- GET/PATCH/DELETE /api/projects/{id}
- GET /api/projects/{id}/pc-status (NEW)
- PATCH supports P&C metadata fields + `completed_steps`

### Admin P&C Reference Data (NEW)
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
- GET /api/export/{project_id}/pdf (NEVER blocked)
- GET /api/export/{project_id}/readiness (can_export always true)

## Data Models (V5)

### Core Entities
- User (id, email, name, organization, tenant_id, role)
- Project (id, tenant_id, owner_id, titel, domein, periode, doelgroepen, probleemschets, status, step_statuses, completed_steps, **P&C fields**, **pc_alignment_status**)
- Outcome (id, project_id, statement, doelgroep, termijn)
- StrategicGoal (id, outcome_id, statement)
- Mechanism (id, strategic_goal_id, statement, assumptions, risks)
- YearGoal (id, strategic_goal_id, statement, year)
- Intervention (id, year_goal_id, statement, owner, timeline, budget_tag)
- Indicator (id, year_goal_id, indicator_type, definition, unit, source, frequency, owner)

### P&C Reference Tables (NEW)
- Domain (id, tenant_id, name, description, order)
- PolicyField (id, tenant_id, domain_id, name, description, order)
- Department (id, tenant_id, name, description, order)
- Team (id, tenant_id, department_id, name, description, order)
- Program (id, tenant_id, name, code, description, order)
- SubProgram (id, tenant_id, program_id, name, code, description, order)

### Validation & Open Points
- OpenPoint (id, project_id, step_key, title, question, severity, status, resolution_text)
- ValidationRun (id, project_id, step_key, score, label, issues, open_points)

## Definition of Done ✅
- [x] Elke stap B-H: coach + validator werkt en is zichtbaar in UI
- [x] Stap J (nu stap 9): open punten kunnen worden opgelost
- [x] Open punten filtering: alleen 'open' status zichtbaar
- [x] Export: NOOIT geblokkeerd (can_export altijd true)
- [x] PDF: professionele opmaak met titelpagina, TOC, 8 hoofdstukken
- [x] Stap Afronden: knop om stappen 1-8 als gereed te markeren
- [x] Multi-tenant + audit trail intact
- [x] P&C referentiestructuur + seeddata
- [x] Stap A uitgebreid met P&C metadata velden
- [x] P&C alignment status tracking
- [x] Backend tests: 100% (43/43 passed - pytest)
- [x] Frontend tests: 100%

## Prioritized Backlog

### P0 (Next Sprint - Fase 2 P&C)
- Admin UI schermen voor beheer referentiedata (domains, policy fields, etc.)
- Vertical slice: Sociaal Domein end-to-end doorwerken

### P1 (Following Sprint - Fase 3/4 P&C)
- **Stap L: P&C-doorvertaling**
  - AI-herschrijven naar programmatekst/jaarplan/begroting
  - Volledige P&C-validatie
  - Mapping UI
- DOCX export template (python-docx)
- Rapport uitbreiden met P&C-paragraaf

### P2 (Nice to have)
- User management within tenant (invite users)
- Role-based access (viewer/editor/admin)
- SSO/OIDC integration (Keycloak)
- Audit trail UI (view history)
- Version history for projects
- Collaboration features (comments, co-editing)
- Template library per domein (Jeugd/Wmo/Schulden)
- BBV-taakvelden als optionele module

## Test Accounts
- Email: test@gemeente.nl
- Password: test123
- Existing project ID: 35d80c4f-8a4b-4902-a1b3-cbc301380b85 (P&C complete)

## Test Reports
- /app/test_reports/iteration_5.json (latest - 100% pass, 43 tests)
- /app/tests/test_backend_api.py (original tests)
- /app/tests/test_pc_features.py (P&C feature tests)

## P&C Seeddata Summary
Reference data "Gemeente NL - basis" is seeded per tenant:
- **5 Domeinen**: Sociaal Domein, Fysiek Domein, Veiligheid, Bedrijfsvoering, Bestuur & Dienstverlening
- **22 Beleidsvelden**: Jeugd, Wmo, Schulddienstverlening, etc.
- **6 Afdelingen**: Afdeling Sociaal, Afdeling Ruimte, etc.
- **10 Teams**: Team Jeugd, Team Wmo, Team Schuldhulp, etc.
- **6 Programma's**: P01-P06 (Sociaal Domein, Jeugd, Schulden, Wonen, Duurzaamheid, Veiligheid)
- **8 Subprogramma's**: Deelprogramma's per programma
