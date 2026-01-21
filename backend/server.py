from fastapi import FastAPI, APIRouter, HTTPException, Depends, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
import json
import io
from emergentintegrations.llm.chat import LlmChat, UserMessage
from pc_models import (
    DomainCreate, DomainResponse, PolicyFieldCreate, PolicyFieldResponse,
    DepartmentCreate, DepartmentResponse, TeamCreate, TeamResponse,
    ProgramCreate, ProgramResponse, SubProgramCreate, SubProgramResponse,
    BudgetItemCreate, BudgetItemResponse, ProjectPCUpdate,
    SEED_DOMAINS, SEED_POLICY_FIELDS, SEED_DEPARTMENTS, SEED_TEAMS,
    SEED_PROGRAMS, SEED_SUBPROGRAMS, PC_ALIGNMENT_INCOMPLETE, PC_ALIGNMENT_COMPLETE
)
from generate_center import (
    GenerateRequest, GenerateResponse, OutputResult,
    MANAGEMENT_SUMMARY_PROMPT, BUDGET_POLICY_PROMPT, PROJECT_PLAN_PROMPT,
    generate_mermaid_diagram, EXCEL_TABS_SCHEMA, EXPORT_FORMATS
)
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import markdown

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET', 'fallback-secret')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Create the main app
app = FastAPI(title="Policy Goal-Tree Wizard API v2")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== MODELS ==============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    organization: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    organization: str
    tenant_id: str
    created_at: str

class TokenResponse(BaseModel):
    token: str
    user: UserResponse

class ProjectCreate(BaseModel):
    titel: str
    domein: Literal["Jeugd", "Wmo", "Schulden", "BW", "Werk", "Onderwijs", "Veiligheid", "Anders"]
    periode: str
    doelgroepen: str
    probleemschets: str
    # P&C metadata (optional at creation, required for full P&C alignment)
    domain_id: Optional[str] = None
    policy_field_id: Optional[str] = None
    department_id: Optional[str] = None
    team_id: Optional[str] = None
    program_id: Optional[str] = None
    subprogram_id: Optional[str] = None
    pc_year: Optional[int] = None
    pc_type: Optional[Literal["begroting", "jaarplan", "programma", "project"]] = None
    pc_relations: Optional[List[str]] = None

class ProjectUpdate(BaseModel):
    titel: Optional[str] = None
    domein: Optional[str] = None
    periode: Optional[str] = None
    doelgroepen: Optional[str] = None
    probleemschets: Optional[str] = None
    status: Optional[Literal["concept", "in_progress", "completed"]] = None
    completed_steps: Optional[Dict[str, bool]] = None
    # P&C metadata
    domain_id: Optional[str] = None
    policy_field_id: Optional[str] = None
    department_id: Optional[str] = None
    team_id: Optional[str] = None
    program_id: Optional[str] = None
    subprogram_id: Optional[str] = None
    pc_year: Optional[int] = None
    pc_type: Optional[Literal["begroting", "jaarplan", "programma", "project"]] = None
    pc_relations: Optional[List[str]] = None

class ProjectResponse(BaseModel):
    id: str
    tenant_id: str
    owner_id: str
    titel: str
    domein: str
    periode: str
    doelgroepen: str
    probleemschets: str
    status: str
    current_step: int
    step_statuses: Optional[Dict[str, str]] = None
    completed_steps: Optional[Dict[str, bool]] = None
    # P&C metadata
    domain_id: Optional[str] = None
    policy_field_id: Optional[str] = None
    department_id: Optional[str] = None
    team_id: Optional[str] = None
    program_id: Optional[str] = None
    subprogram_id: Optional[str] = None
    pc_year: Optional[int] = None
    pc_type: Optional[str] = None
    pc_relations: Optional[List[str]] = None
    pc_alignment_status: Optional[str] = None
    created_at: str
    updated_at: str

class OutcomeCreate(BaseModel):
    project_id: str
    statement: str
    doelgroep: str
    termijn: str

class OutcomeResponse(BaseModel):
    id: str
    project_id: str
    statement: str
    doelgroep: str
    termijn: str
    score: Optional[int] = None
    ai_notes: Optional[str] = None
    created_at: str

class StrategicGoalCreate(BaseModel):
    outcome_id: str
    statement: str

class StrategicGoalResponse(BaseModel):
    id: str
    outcome_id: str
    statement: str
    score: Optional[int] = None
    ai_notes: Optional[str] = None
    created_at: str

# Step E: Mechanisms
class MechanismCreate(BaseModel):
    strategic_goal_id: str
    statement: str
    assumptions: Optional[str] = None
    risks: Optional[str] = None

class MechanismResponse(BaseModel):
    id: str
    strategic_goal_id: str
    statement: str
    assumptions: Optional[str] = None
    risks: Optional[str] = None
    created_at: str

# Step F: Year Goals
class YearGoalCreate(BaseModel):
    strategic_goal_id: str
    statement: str
    year: int

class YearGoalResponse(BaseModel):
    id: str
    strategic_goal_id: str
    statement: str
    year: int
    score: Optional[int] = None
    ai_notes: Optional[str] = None
    created_at: str

# Step G: Interventions
class InterventionCreate(BaseModel):
    year_goal_id: str
    statement: str
    owner: Optional[str] = None
    timeline: Optional[str] = None
    budget_tag: Optional[str] = None

class InterventionResponse(BaseModel):
    id: str
    year_goal_id: str
    statement: str
    owner: Optional[str] = None
    timeline: Optional[str] = None
    budget_tag: Optional[str] = None
    created_at: str

# Step H: Indicators
class IndicatorCreate(BaseModel):
    year_goal_id: str
    indicator_type: Literal["outcome", "output", "financial"]
    definition: str
    unit: Optional[str] = None
    source: Optional[str] = None
    frequency: Optional[str] = None
    owner: Optional[str] = None

class IndicatorResponse(BaseModel):
    id: str
    year_goal_id: str
    indicator_type: str
    definition: str
    unit: Optional[str] = None
    source: Optional[str] = None
    frequency: Optional[str] = None
    owner: Optional[str] = None
    created_at: str

class WizardStepSave(BaseModel):
    project_id: str
    step_key: str
    data: dict

# ============== NEW V2 MODELS ==============

class CoachFeedbackItem(BaseModel):
    field_path: str
    suggested_text: str

class CoachResponse(BaseModel):
    step_key: str
    summary: str
    feedback: List[str]
    rewrite_suggestions: List[CoachFeedbackItem]

class ValidatorIssue(BaseModel):
    type: Literal["STRUCTUUR", "TAAL", "MEETBAARHEID", "CONSISTENTIE", "HIERARCHIE"]
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    message: str
    fix_suggestion: str
    field_path: Optional[str] = None

class OpenPointItem(BaseModel):
    id: str
    title: str
    question: str
    related_field_paths: List[str]
    severity: Literal["HIGH", "MEDIUM", "LOW"]

class ValidatorResponse(BaseModel):
    step_key: str
    score: int
    label: Literal["OK", "WAARSCHUWING", "BLOKKADE"]
    issues: List[ValidatorIssue]
    open_points: List[OpenPointItem]
    rewritten_candidate: Optional[str] = None

class AIRequest(BaseModel):
    project_id: str
    step_key: str
    content: str
    context: Optional[dict] = None

class OpenPointCreate(BaseModel):
    project_id: str
    step_key: str
    title: str
    question: str
    related_field_paths: List[str]
    severity: Literal["HIGH", "MEDIUM", "LOW"]

class OpenPointUpdate(BaseModel):
    status: Literal["open", "resolved", "accepted"]
    resolution_text: Optional[str] = None

class OpenPointResponse(BaseModel):
    id: str
    project_id: str
    step_key: str
    title: str
    question: str
    related_field_paths: List[str]
    severity: str
    status: str
    resolution_text: Optional[str] = None
    created_at: str
    updated_at: str

class ValidationRunResponse(BaseModel):
    id: str
    project_id: str
    step_key: str
    run_type: str
    score: int
    label: str
    issues: List[dict]
    open_points: List[dict]
    created_at: str

class GenerateDocumentRequest(BaseModel):
    project_id: str

class ExportReadinessResponse(BaseModel):
    can_export: bool
    has_blokkade: bool
    unresolved_high_open_points: int
    warnings: List[str]

# ============== AUTH HELPERS ==============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, tenant_id: str) -> str:
    payload = {
        "user_id": user_id,
        "tenant_id": tenant_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Gebruiker niet gevonden")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token verlopen")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Ongeldig token")

# ============== AUTH ROUTES ==============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email al geregistreerd")
    
    user_id = str(uuid.uuid4())
    tenant_id = str(uuid.uuid4())
    
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "name": user_data.name,
        "organization": user_data.organization,
        "tenant_id": tenant_id,
        "role": "admin",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    token = create_token(user_id, tenant_id)
    return TokenResponse(
        token=token,
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            name=user_data.name,
            organization=user_data.organization,
            tenant_id=tenant_id,
            created_at=user_doc["created_at"]
        )
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Ongeldige inloggegevens")
    
    token = create_token(user["id"], user["tenant_id"])
    return TokenResponse(
        token=token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            organization=user["organization"],
            tenant_id=user["tenant_id"],
            created_at=user["created_at"]
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        organization=user["organization"],
        tenant_id=user["tenant_id"],
        created_at=user["created_at"]
    )

# ============== PROJECT ROUTES ==============

@api_router.post("/projects", response_model=ProjectResponse)
async def create_project(project_data: ProjectCreate, user: dict = Depends(get_current_user)):
    project_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Calculate P&C alignment status
    pc_fields = [project_data.domain_id, project_data.policy_field_id, 
                 project_data.department_id, project_data.program_id]
    pc_alignment_status = PC_ALIGNMENT_COMPLETE if all(pc_fields) else PC_ALIGNMENT_INCOMPLETE
    
    project_doc = {
        "id": project_id,
        "tenant_id": user["tenant_id"],
        "owner_id": user["id"],
        "titel": project_data.titel,
        "domein": project_data.domein,
        "periode": project_data.periode,
        "doelgroepen": project_data.doelgroepen,
        "probleemschets": project_data.probleemschets,
        "status": "concept",
        "current_step": 1,
        "step_statuses": {},
        "completed_steps": {},
        # P&C metadata
        "domain_id": project_data.domain_id,
        "policy_field_id": project_data.policy_field_id,
        "department_id": project_data.department_id,
        "team_id": project_data.team_id,
        "program_id": project_data.program_id,
        "subprogram_id": project_data.subprogram_id,
        "pc_year": project_data.pc_year,
        "pc_type": project_data.pc_type,
        "pc_relations": project_data.pc_relations or [],
        "pc_alignment_status": pc_alignment_status,
        "created_at": now,
        "updated_at": now
    }
    
    await db.projects.insert_one(project_doc)
    return ProjectResponse(**{k: v for k, v in project_doc.items() if k != "_id"})

@api_router.get("/projects", response_model=List[ProjectResponse])
async def get_projects(user: dict = Depends(get_current_user)):
    projects = await db.projects.find(
        {"tenant_id": user["tenant_id"]}, 
        {"_id": 0}
    ).sort("updated_at", -1).to_list(100)
    return [ProjectResponse(**p) for p in projects]

@api_router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one(
        {"id": project_id, "tenant_id": user["tenant_id"]},
        {"_id": 0}
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    return ProjectResponse(**project)

@api_router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, update_data: ProjectUpdate, user: dict = Depends(get_current_user)):
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # If P&C fields are being updated, recalculate alignment status
    pc_field_names = ['domain_id', 'policy_field_id', 'department_id', 'program_id']
    if any(f in update_dict for f in pc_field_names):
        # Get current project to merge with updates
        current = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
        if current:
            merged = {**current, **update_dict}
            pc_fields = [merged.get(f) for f in pc_field_names]
            update_dict["pc_alignment_status"] = PC_ALIGNMENT_COMPLETE if all(pc_fields) else PC_ALIGNMENT_INCOMPLETE
    
    result = await db.projects.find_one_and_update(
        {"id": project_id, "tenant_id": user["tenant_id"]},
        {"$set": update_dict},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    result.pop("_id", None)
    return ProjectResponse(**result)

@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user: dict = Depends(get_current_user)):
    result = await db.projects.delete_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    await db.wizard_steps.delete_many({"project_id": project_id})
    await db.outcomes.delete_many({"project_id": project_id})
    await db.strategic_goals.delete_many({"project_id": project_id})
    await db.open_points.delete_many({"project_id": project_id})
    await db.validation_runs.delete_many({"project_id": project_id})
    
    return {"message": "Project verwijderd"}

# ============== WIZARD STEP ROUTES ==============

@api_router.post("/wizard/save")
async def save_wizard_step(step_data: WizardStepSave, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": step_data.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.wizard_steps.update_one(
        {"project_id": step_data.project_id, "step_key": step_data.step_key},
        {"$set": {
            "project_id": step_data.project_id,
            "step_key": step_data.step_key,
            "data": step_data.data,
            "updated_at": now
        }},
        upsert=True
    )
    
    return {"message": "Stap opgeslagen", "timestamp": now}

@api_router.get("/wizard/{project_id}")
async def get_wizard_data(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    steps = await db.wizard_steps.find({"project_id": project_id}, {"_id": 0}).to_list(20)
    wizard_data = {}
    for step in steps:
        wizard_data[step["step_key"]] = {
            "data": step["data"],
            "updated_at": step.get("updated_at")
        }
    
    return {"project_id": project_id, "steps": wizard_data}

@api_router.patch("/wizard/{project_id}/step/{step_number}")
async def update_current_step(project_id: str, step_number: int, user: dict = Depends(get_current_user)):
    result = await db.projects.find_one_and_update(
        {"id": project_id, "tenant_id": user["tenant_id"]},
        {"$set": {"current_step": step_number, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    return {"message": "Stap bijgewerkt", "current_step": step_number}

# ============== OUTCOME ROUTES ==============

@api_router.post("/outcomes", response_model=OutcomeResponse)
async def create_outcome(outcome_data: OutcomeCreate, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": outcome_data.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    outcome_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    outcome_doc = {
        "id": outcome_id,
        "project_id": outcome_data.project_id,
        "statement": outcome_data.statement,
        "doelgroep": outcome_data.doelgroep,
        "termijn": outcome_data.termijn,
        "score": None,
        "ai_notes": None,
        "created_at": now
    }
    
    await db.outcomes.insert_one(outcome_doc)
    return OutcomeResponse(**{k: v for k, v in outcome_doc.items() if k != "_id"})

@api_router.get("/outcomes/{project_id}", response_model=List[OutcomeResponse])
async def get_outcomes(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    outcomes = await db.outcomes.find({"project_id": project_id}, {"_id": 0}).to_list(50)
    return [OutcomeResponse(**o) for o in outcomes]

@api_router.delete("/outcomes/{outcome_id}")
async def delete_outcome(outcome_id: str, user: dict = Depends(get_current_user)):
    outcome = await db.outcomes.find_one({"id": outcome_id})
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome niet gevonden")
    
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.outcomes.delete_one({"id": outcome_id})
    await db.strategic_goals.delete_many({"outcome_id": outcome_id})
    
    return {"message": "Outcome verwijderd"}

# ============== STRATEGIC GOAL ROUTES ==============

@api_router.post("/strategic-goals", response_model=StrategicGoalResponse)
async def create_strategic_goal(goal_data: StrategicGoalCreate, user: dict = Depends(get_current_user)):
    outcome = await db.outcomes.find_one({"id": goal_data.outcome_id})
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome niet gevonden")
    
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    goal_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    goal_doc = {
        "id": goal_id,
        "outcome_id": goal_data.outcome_id,
        "statement": goal_data.statement,
        "score": None,
        "ai_notes": None,
        "created_at": now
    }
    
    await db.strategic_goals.insert_one(goal_doc)
    return StrategicGoalResponse(**{k: v for k, v in goal_doc.items() if k != "_id"})

@api_router.get("/strategic-goals/{outcome_id}", response_model=List[StrategicGoalResponse])
async def get_strategic_goals(outcome_id: str, user: dict = Depends(get_current_user)):
    outcome = await db.outcomes.find_one({"id": outcome_id})
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome niet gevonden")
    
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    goals = await db.strategic_goals.find({"outcome_id": outcome_id}, {"_id": 0}).to_list(50)
    return [StrategicGoalResponse(**g) for g in goals]

@api_router.delete("/strategic-goals/{goal_id}")
async def delete_strategic_goal(goal_id: str, user: dict = Depends(get_current_user)):
    goal = await db.strategic_goals.find_one({"id": goal_id})
    if not goal:
        raise HTTPException(status_code=404, detail="Doel niet gevonden")
    
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.strategic_goals.delete_one({"id": goal_id})
    return {"message": "Strategisch doel verwijderd"}

# ============== MECHANISM ROUTES (Step E) ==============

@api_router.post("/mechanisms", response_model=MechanismResponse)
async def create_mechanism(data: MechanismCreate, user: dict = Depends(get_current_user)):
    goal = await db.strategic_goals.find_one({"id": data.strategic_goal_id})
    if not goal:
        raise HTTPException(status_code=404, detail="Strategisch doel niet gevonden")
    
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    mech_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    doc = {
        "id": mech_id,
        "strategic_goal_id": data.strategic_goal_id,
        "statement": data.statement,
        "assumptions": data.assumptions,
        "risks": data.risks,
        "created_at": now
    }
    await db.mechanisms.insert_one(doc)
    return MechanismResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.get("/mechanisms/{strategic_goal_id}", response_model=List[MechanismResponse])
async def get_mechanisms(strategic_goal_id: str, user: dict = Depends(get_current_user)):
    goal = await db.strategic_goals.find_one({"id": strategic_goal_id})
    if not goal:
        raise HTTPException(status_code=404, detail="Strategisch doel niet gevonden")
    
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    items = await db.mechanisms.find({"strategic_goal_id": strategic_goal_id}, {"_id": 0}).to_list(50)
    return [MechanismResponse(**i) for i in items]

@api_router.delete("/mechanisms/{mechanism_id}")
async def delete_mechanism(mechanism_id: str, user: dict = Depends(get_current_user)):
    mech = await db.mechanisms.find_one({"id": mechanism_id})
    if not mech:
        raise HTTPException(status_code=404, detail="Mechanisme niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": mech["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.mechanisms.delete_one({"id": mechanism_id})
    return {"message": "Mechanisme verwijderd"}

# ============== YEAR GOAL ROUTES (Step F) ==============

@api_router.post("/year-goals", response_model=YearGoalResponse)
async def create_year_goal(data: YearGoalCreate, user: dict = Depends(get_current_user)):
    goal = await db.strategic_goals.find_one({"id": data.strategic_goal_id})
    if not goal:
        raise HTTPException(status_code=404, detail="Strategisch doel niet gevonden")
    
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    yg_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    doc = {
        "id": yg_id,
        "strategic_goal_id": data.strategic_goal_id,
        "statement": data.statement,
        "year": data.year,
        "score": None,
        "ai_notes": None,
        "created_at": now
    }
    await db.year_goals.insert_one(doc)
    return YearGoalResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.get("/year-goals/{strategic_goal_id}", response_model=List[YearGoalResponse])
async def get_year_goals(strategic_goal_id: str, user: dict = Depends(get_current_user)):
    goal = await db.strategic_goals.find_one({"id": strategic_goal_id})
    if not goal:
        raise HTTPException(status_code=404, detail="Strategisch doel niet gevonden")
    
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    items = await db.year_goals.find({"strategic_goal_id": strategic_goal_id}, {"_id": 0}).to_list(50)
    return [YearGoalResponse(**i) for i in items]

@api_router.delete("/year-goals/{year_goal_id}")
async def delete_year_goal(year_goal_id: str, user: dict = Depends(get_current_user)):
    yg = await db.year_goals.find_one({"id": year_goal_id})
    if not yg:
        raise HTTPException(status_code=404, detail="Jaardoel niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.year_goals.delete_one({"id": year_goal_id})
    await db.interventions.delete_many({"year_goal_id": year_goal_id})
    await db.indicators.delete_many({"year_goal_id": year_goal_id})
    return {"message": "Jaardoel verwijderd"}

# ============== INTERVENTION ROUTES (Step G) ==============

@api_router.post("/interventions", response_model=InterventionResponse)
async def create_intervention(data: InterventionCreate, user: dict = Depends(get_current_user)):
    yg = await db.year_goals.find_one({"id": data.year_goal_id})
    if not yg:
        raise HTTPException(status_code=404, detail="Jaardoel niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    int_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    doc = {
        "id": int_id,
        "year_goal_id": data.year_goal_id,
        "statement": data.statement,
        "owner": data.owner,
        "timeline": data.timeline,
        "budget_tag": data.budget_tag,
        "created_at": now
    }
    await db.interventions.insert_one(doc)
    return InterventionResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.get("/interventions/{year_goal_id}", response_model=List[InterventionResponse])
async def get_interventions(year_goal_id: str, user: dict = Depends(get_current_user)):
    yg = await db.year_goals.find_one({"id": year_goal_id})
    if not yg:
        raise HTTPException(status_code=404, detail="Jaardoel niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    items = await db.interventions.find({"year_goal_id": year_goal_id}, {"_id": 0}).to_list(50)
    return [InterventionResponse(**i) for i in items]

@api_router.delete("/interventions/{intervention_id}")
async def delete_intervention(intervention_id: str, user: dict = Depends(get_current_user)):
    inv = await db.interventions.find_one({"id": intervention_id})
    if not inv:
        raise HTTPException(status_code=404, detail="Interventie niet gevonden")
    
    yg = await db.year_goals.find_one({"id": inv["year_goal_id"]})
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.interventions.delete_one({"id": intervention_id})
    return {"message": "Interventie verwijderd"}

# ============== INDICATOR ROUTES (Step H) ==============

@api_router.post("/indicators", response_model=IndicatorResponse)
async def create_indicator(data: IndicatorCreate, user: dict = Depends(get_current_user)):
    yg = await db.year_goals.find_one({"id": data.year_goal_id})
    if not yg:
        raise HTTPException(status_code=404, detail="Jaardoel niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    ind_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    doc = {
        "id": ind_id,
        "year_goal_id": data.year_goal_id,
        "indicator_type": data.indicator_type,
        "definition": data.definition,
        "unit": data.unit,
        "source": data.source,
        "frequency": data.frequency,
        "owner": data.owner,
        "created_at": now
    }
    await db.indicators.insert_one(doc)
    return IndicatorResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.get("/indicators/{year_goal_id}", response_model=List[IndicatorResponse])
async def get_indicators(year_goal_id: str, user: dict = Depends(get_current_user)):
    yg = await db.year_goals.find_one({"id": year_goal_id})
    if not yg:
        raise HTTPException(status_code=404, detail="Jaardoel niet gevonden")
    
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    items = await db.indicators.find({"year_goal_id": year_goal_id}, {"_id": 0}).to_list(50)
    return [IndicatorResponse(**i) for i in items]

@api_router.delete("/indicators/{indicator_id}")
async def delete_indicator(indicator_id: str, user: dict = Depends(get_current_user)):
    ind = await db.indicators.find_one({"id": indicator_id})
    if not ind:
        raise HTTPException(status_code=404, detail="Indicator niet gevonden")
    
    yg = await db.year_goals.find_one({"id": ind["year_goal_id"]})
    goal = await db.strategic_goals.find_one({"id": yg["strategic_goal_id"]})
    outcome = await db.outcomes.find_one({"id": goal["outcome_id"]})
    project = await db.projects.find_one({"id": outcome["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    await db.indicators.delete_one({"id": indicator_id})
    return {"message": "Indicator verwijderd"}

# ============== AI ROUTES V2 ==============

async def get_llm_chat(system_message: str) -> LlmChat:
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    chat = LlmChat(
        api_key=api_key,
        session_id=str(uuid.uuid4()),
        system_message=system_message
    )
    chat.with_model("openai", "gpt-5.2")
    return chat

STEP_HINTS = {
    "B": {"name": "Ambitie", "hint": "Beschrijf de langetermijnvisie zonder interventies te noemen."},
    "C": {"name": "Outcomes", "hint": "Template: Voor [doelgroep] is [situatie] binnen [termijn] [meetbaar anders]."},
    "D": {"name": "Strategische Doelen", "hint": "Max 5-7 doelen per outcome, hiërarchisch correct."},
    "E": {"name": "Mechanismen", "hint": "Verklaar waarom de strategie werkt (causaliteit). Benoem aannames en risico's."},
    "F": {"name": "Jaardoelen", "hint": "Concrete, meetbare doelen voor 1 jaar. Haalbaar binnen het jaar."},
    "G": {"name": "Interventies", "hint": "Activiteiten gekoppeld aan jaardoelen. Wie, wat, wanneer."},
    "H": {"name": "Indicatoren", "hint": "Minimaal 1 outcome-indicator per jaardoel. Definieer eenheid, bron, frequentie."}
}

COACH_SYSTEM_PROMPT = """Je bent een ervaren beleidscoach voor Nederlandse gemeenten. 
Je taak is om constructieve begeleiding te geven zonder te blokkeren.

STRIKTE REGELS:
- Gebruik ALLEEN informatie die de gebruiker heeft gegeven
- Voeg GEEN cijfers, bronnen, wetten of feiten toe
- Geef herformuleringen die de betekenis behouden maar de formulering verbeteren
- Max 5 zinnen samenvatting, max 3 feedback bullets

Geef EXACT dit JSON-formaat terug:
{
  "step_key": "<step>",
  "summary": "max 5 zinnen samenvatting van de input",
  "feedback": ["bullet 1", "bullet 2", "bullet 3"],
  "rewrite_suggestions": [
    {"field_path": "veldnaam", "suggested_text": "verbeterde tekst"}
  ]
}"""

VALIDATOR_SYSTEM_PROMPT = """Je bent een strikte beleidsvalidator voor Nederlandse gemeenten.
Je taak is om de kwaliteit te beoordelen en open punten te identificeren.

STRIKTE ANTI-HALLUCINATIE REGELS:
- Gebruik ALLEEN informatie die de gebruiker heeft gegeven
- Als informatie ontbreekt → maak een open_point, verzin NIETS
- Geen cijfers, bronnen, wetten of feiten toevoegen
- rewritten_candidate mag alleen herformuleren, niet toevoegen

BLOKKADE alleen bij:
- Outcome zonder doelgroep of termijn
- Strategisch doel dat eigenlijk interventie is
- Fundamenteel ontbrekende structuur

Geef EXACT dit JSON-formaat terug:
{
  "step_key": "<step>",
  "score": 0-100,
  "label": "OK" | "WAARSCHUWING" | "BLOKKADE",
  "issues": [
    {
      "type": "STRUCTUUR" | "TAAL" | "MEETBAARHEID" | "CONSISTENTIE" | "HIERARCHIE",
      "severity": "LOW" | "MEDIUM" | "HIGH",
      "message": "korte feedback",
      "fix_suggestion": "concrete actie",
      "field_path": "optioneel veldpad"
    }
  ],
  "open_points": [
    {
      "id": "OP-001",
      "title": "korte titel",
      "question": "vraag aan gebruiker",
      "related_field_paths": ["veld1"],
      "severity": "HIGH" | "MEDIUM" | "LOW"
    }
  ],
  "rewritten_candidate": "optioneel: verbeterde versie"
}

Max 3 issues, open_points zoveel als nodig."""

@api_router.post("/ai/coach", response_model=CoachResponse)
async def ai_coach_v2(request: AIRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    step_info = STEP_HINTS.get(request.step_key, {"name": request.step_key, "hint": ""})
    
    try:
        chat = await get_llm_chat(COACH_SYSTEM_PROMPT)
        context_str = f"\nProject: {project['titel']}\nDoelgroepen: {project['doelgroepen']}\nExtra context: {json.dumps(request.context)}" if request.context else f"\nProject: {project['titel']}\nDoelgroepen: {project['doelgroepen']}"
        
        user_message = UserMessage(text=f"""Stap: {request.step_key} - {step_info['name']}
Hint: {step_info['hint']}
{context_str}

Input van gebruiker:
{request.content}""")
        
        response = await chat.send_message(user_message)
        
        # Log for audit (metadata only)
        await db.ai_audit_log.insert_one({
            "project_id": request.project_id,
            "step_key": request.step_key,
            "type": "coach",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user["id"],
            "content_length": len(request.content),
            "response_length": len(response)
        })
        
        # Parse JSON
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                result = json.loads(response[json_start:json_end])
                return CoachResponse(
                    step_key=request.step_key,
                    summary=result.get("summary", ""),
                    feedback=result.get("feedback", [])[:3],
                    rewrite_suggestions=[
                        CoachFeedbackItem(**s) for s in result.get("rewrite_suggestions", [])[:5]
                    ]
                )
        except json.JSONDecodeError:
            pass
        
        return CoachResponse(
            step_key=request.step_key,
            summary="Feedback kon niet worden verwerkt.",
            feedback=["Probeer opnieuw of pas de input aan."],
            rewrite_suggestions=[]
        )
    except Exception as e:
        logger.error(f"AI Coach error: {e}")
        raise HTTPException(status_code=500, detail="AI Coach tijdelijk niet beschikbaar")

@api_router.post("/ai/validate", response_model=ValidatorResponse)
async def ai_validate_v2(request: AIRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    step_info = STEP_HINTS.get(request.step_key, {"name": request.step_key, "hint": ""})
    
    try:
        chat = await get_llm_chat(VALIDATOR_SYSTEM_PROMPT)
        context_str = f"\nProject: {project['titel']}\nDoelgroepen: {project['doelgroepen']}\nExtra context: {json.dumps(request.context)}" if request.context else f"\nProject: {project['titel']}\nDoelgroepen: {project['doelgroepen']}"
        
        user_message = UserMessage(text=f"""Valideer stap: {request.step_key} - {step_info['name']}
Verwachting: {step_info['hint']}
{context_str}

Input van gebruiker:
{request.content}""")
        
        response = await chat.send_message(user_message)
        
        # Parse JSON
        result = None
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                result = json.loads(response[json_start:json_end])
        except json.JSONDecodeError:
            result = {"score": 50, "label": "WAARSCHUWING", "issues": [], "open_points": []}
        
        if not result:
            result = {"score": 50, "label": "WAARSCHUWING", "issues": [], "open_points": []}
        
        # Save ValidationRun
        run_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        validation_run = {
            "id": run_id,
            "project_id": request.project_id,
            "step_key": request.step_key,
            "run_type": "validate",
            "score": result.get("score", 50),
            "label": result.get("label", "WAARSCHUWING"),
            "issues": result.get("issues", [])[:3],
            "open_points": result.get("open_points", []),
            "created_at": now
        }
        await db.validation_runs.insert_one(validation_run)
        
        # Update step status
        await db.projects.update_one(
            {"id": request.project_id},
            {"$set": {f"step_statuses.{request.step_key}": result.get("label", "WAARSCHUWING")}}
        )
        
        # Create OpenPoints from validation
        for op in result.get("open_points", []):
            existing = await db.open_points.find_one({
                "project_id": request.project_id,
                "title": op.get("title", "")
            })
            if not existing:
                await db.open_points.insert_one({
                    "id": op.get("id", f"OP-{str(uuid.uuid4())[:8]}"),
                    "project_id": request.project_id,
                    "step_key": request.step_key,
                    "title": op.get("title", ""),
                    "question": op.get("question", ""),
                    "related_field_paths": op.get("related_field_paths", []),
                    "severity": op.get("severity", "MEDIUM"),
                    "status": "open",
                    "resolution_text": None,
                    "created_at": now,
                    "updated_at": now
                })
        
        # Log for audit
        await db.ai_audit_log.insert_one({
            "project_id": request.project_id,
            "step_key": request.step_key,
            "type": "validate",
            "timestamp": now,
            "user_id": user["id"],
            "content_length": len(request.content),
            "response_length": len(response),
            "score": result.get("score", 50),
            "label": result.get("label", "WAARSCHUWING")
        })
        
        return ValidatorResponse(
            step_key=request.step_key,
            score=result.get("score", 50),
            label=result.get("label", "WAARSCHUWING"),
            issues=[ValidatorIssue(**i) for i in result.get("issues", [])[:3]],
            open_points=[OpenPointItem(**op) for op in result.get("open_points", [])],
            rewritten_candidate=result.get("rewritten_candidate")
        )
    except Exception as e:
        logger.error(f"AI Validate error: {e}")
        raise HTTPException(status_code=500, detail="AI Validator tijdelijk niet beschikbaar")

# ============== OPEN POINTS ROUTES ==============

@api_router.get("/open-points/{project_id}", response_model=List[OpenPointResponse])
async def get_open_points(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    points = await db.open_points.find({"project_id": project_id}, {"_id": 0}).to_list(100)
    return [OpenPointResponse(**p) for p in points]

@api_router.patch("/open-points/{point_id}", response_model=OpenPointResponse)
async def update_open_point(point_id: str, update: OpenPointUpdate, user: dict = Depends(get_current_user)):
    point = await db.open_points.find_one({"id": point_id})
    if not point:
        raise HTTPException(status_code=404, detail="Open punt niet gevonden")
    
    project = await db.projects.find_one({"id": point["project_id"], "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=403, detail="Geen toegang")
    
    # Validate: HIGH severity needs resolution_text for 'accepted'
    if update.status == "accepted" and point["severity"] == "HIGH" and not update.resolution_text:
        raise HTTPException(status_code=400, detail="HIGH severity punten vereisen een motivatie")
    
    now = datetime.now(timezone.utc).isoformat()
    update_dict = {
        "status": update.status,
        "updated_at": now
    }
    if update.resolution_text:
        update_dict["resolution_text"] = update.resolution_text
    
    result = await db.open_points.find_one_and_update(
        {"id": point_id},
        {"$set": update_dict},
        return_document=True
    )
    result.pop("_id", None)
    return OpenPointResponse(**result)

# ============== VALIDATION RUNS ==============

@api_router.get("/validation-runs/{project_id}", response_model=List[ValidationRunResponse])
async def get_validation_runs(project_id: str, step_key: Optional[str] = None, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    query = {"project_id": project_id}
    if step_key:
        query["step_key"] = step_key
    
    runs = await db.validation_runs.find(query, {"_id": 0}).sort("created_at", -1).to_list(50)
    return [ValidationRunResponse(**r) for r in runs]

# ============== EXPORT READINESS ==============

@api_router.get("/export/{project_id}/readiness", response_model=ExportReadinessResponse)
async def check_export_readiness(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    step_statuses = project.get("step_statuses", {})
    has_blokkade = "BLOKKADE" in step_statuses.values()
    
    open_points = await db.open_points.find({
        "project_id": project_id,
        "severity": "HIGH",
        "status": "open"
    }, {"_id": 0}).to_list(100)
    
    unresolved_high = len(open_points)
    
    warnings = []
    if has_blokkade:
        warnings.append("Let op: er zijn stappen met BLOKKADE status.")
    if unresolved_high > 0:
        warnings.append(f"Let op: er zijn {unresolved_high} onopgeloste HIGH-priority open punten.")
    
    waarschuwingen = [k for k, v in step_statuses.items() if v == "WAARSCHUWING"]
    if waarschuwingen:
        warnings.append(f"Stappen met waarschuwingen: {', '.join(waarschuwingen)}")
    
    # Always allow export - no blocking
    can_export = True
    
    return ExportReadinessResponse(
        can_export=can_export,
        has_blokkade=has_blokkade,
        unresolved_high_open_points=unresolved_high,
        warnings=warnings
    )

# ============== DOCUMENT GENERATION ==============

@api_router.post("/ai/generate")
async def ai_generate_document(request: GenerateDocumentRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    wizard_steps = await db.wizard_steps.find({"project_id": request.project_id}, {"_id": 0}).to_list(20)
    outcomes = await db.outcomes.find({"project_id": request.project_id}, {"_id": 0}).to_list(50)
    
    outcome_ids = [o["id"] for o in outcomes]
    strategic_goals = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    open_points = await db.open_points.find({"project_id": request.project_id}, {"_id": 0}).to_list(100)
    
    system_message = """Je bent een beleidsdocument-generator voor Nederlandse gemeenten.
Genereer op basis van de aangeleverde data een professioneel beleidsdocument.

STRIKTE REGELS:
- Gebruik ALLEEN user-provided content
- Als info ontbreekt: markeer als "[NOG IN TE VULLEN]"
- Geen cijfers, bronnen, wetten of feiten verzinnen

Geef output als JSON met:
{
  "executive_summary": "max 500 woorden managementsamenvatting",
  "goal_tree": {
    "ambitie": "...",
    "outcomes": [
      {
        "statement": "...",
        "strategic_goals": ["..."]
      }
    ]
  },
  "yearplan_matrix": [
    {"outcome": "...", "strategic_goal": "...", "year_goal": "...", "intervention": "...", "indicator": "..."}
  ],
  "open_points": [
    {"title": "...", "status": "...", "resolution": "..."}
  ]
}"""

    project_context = {
        "project": project,
        "wizard_data": {step["step_key"]: step["data"] for step in wizard_steps},
        "outcomes": outcomes,
        "strategic_goals": strategic_goals,
        "open_points": open_points
    }
    
    try:
        chat = await get_llm_chat(system_message)
        user_message = UserMessage(text=f"Genereer een beleidsdocument voor:\n\n{json.dumps(project_context, ensure_ascii=False, indent=2)}")
        response = await chat.send_message(user_message)
        
        result = {}
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                result = json.loads(response[json_start:json_end])
        except json.JSONDecodeError:
            result = {"executive_summary": response, "goal_tree": {}, "yearplan_matrix": [], "open_points": []}
        
        return {
            "project_id": request.project_id,
            "goal_tree": result.get("goal_tree", {}),
            "executive_summary": result.get("executive_summary", ""),
            "yearplan_matrix": result.get("yearplan_matrix", []),
            "open_points": result.get("open_points", []),
            "raw_data": project_context,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"AI Generate error: {e}")
        raise HTTPException(status_code=500, detail="Document generator tijdelijk niet beschikbaar")

# ============== GENERATE CENTER ==============

async def get_project_full_data(project_id: str, tenant_id: str) -> dict:
    """Get all project data for generation"""
    project = await db.projects.find_one({"id": project_id, "tenant_id": tenant_id}, {"_id": 0})
    if not project:
        return None
    
    # Get wizard data
    wizard_steps = await db.wizard_steps.find({"project_id": project_id}, {"_id": 0}).to_list(20)
    wizard_data = {step["step_key"]: step.get("data", {}) for step in wizard_steps}
    
    # Get outcomes
    outcomes = await db.outcomes.find({"project_id": project_id}, {"_id": 0}).to_list(50)
    outcome_ids = [o["id"] for o in outcomes]
    
    # Get strategic goals
    strategic_goals_list = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    strategic_goals = {}
    for o in outcomes:
        strategic_goals[o["id"]] = [g for g in strategic_goals_list if g["outcome_id"] == o["id"]]
    
    # Get mechanisms
    sg_ids = [g["id"] for g in strategic_goals_list]
    mechanisms_list = await db.mechanisms.find({"strategic_goal_id": {"$in": sg_ids}}, {"_id": 0}).to_list(200)
    mechanisms = {}
    for sg in strategic_goals_list:
        mechanisms[sg["id"]] = [m for m in mechanisms_list if m["strategic_goal_id"] == sg["id"]]
    
    # Get year goals
    year_goals_list = await db.year_goals.find({"strategic_goal_id": {"$in": sg_ids}}, {"_id": 0}).to_list(200)
    year_goals = {}
    for sg in strategic_goals_list:
        year_goals[sg["id"]] = [yg for yg in year_goals_list if yg["strategic_goal_id"] == sg["id"]]
    
    # Get interventions
    yg_ids = [yg["id"] for yg in year_goals_list]
    interventions_list = await db.interventions.find({"year_goal_id": {"$in": yg_ids}}, {"_id": 0}).to_list(500)
    interventions = {}
    for yg in year_goals_list:
        interventions[yg["id"]] = [i for i in interventions_list if i["year_goal_id"] == yg["id"]]
    
    # Get indicators
    indicators_list = await db.indicators.find({"year_goal_id": {"$in": yg_ids}}, {"_id": 0}).to_list(500)
    indicators = {}
    for yg in year_goals_list:
        indicators[yg["id"]] = [ind for ind in indicators_list if ind["year_goal_id"] == yg["id"]]
    
    # Get open points
    open_points = await db.open_points.find({"project_id": project_id}, {"_id": 0}).to_list(200)
    
    # Get P&C reference data names
    pc_context = {}
    if project.get("domain_id"):
        d = await db.domains.find_one({"id": project["domain_id"]}, {"_id": 0, "name": 1})
        pc_context["domain"] = d["name"] if d else None
    if project.get("policy_field_id"):
        pf = await db.policy_fields.find_one({"id": project["policy_field_id"]}, {"_id": 0, "name": 1})
        pc_context["policy_field"] = pf["name"] if pf else None
    if project.get("department_id"):
        dept = await db.departments.find_one({"id": project["department_id"]}, {"_id": 0, "name": 1})
        pc_context["department"] = dept["name"] if dept else None
    if project.get("team_id"):
        team = await db.teams.find_one({"id": project["team_id"]}, {"_id": 0, "name": 1})
        pc_context["team"] = team["name"] if team else None
    if project.get("program_id"):
        prog = await db.programs.find_one({"id": project["program_id"]}, {"_id": 0, "name": 1, "code": 1})
        pc_context["program"] = f"{prog.get('code', '')}: {prog['name']}" if prog else None
    if project.get("subprogram_id"):
        sub = await db.subprograms.find_one({"id": project["subprogram_id"]}, {"_id": 0, "name": 1, "code": 1})
        pc_context["subprogram"] = f"{sub.get('code', '')}: {sub['name']}" if sub else None
    
    return {
        "project": project,
        "wizard_data": wizard_data,
        "outcomes": outcomes,
        "strategic_goals": strategic_goals,
        "strategic_goals_list": strategic_goals_list,
        "mechanisms": mechanisms,
        "year_goals": year_goals,
        "year_goals_list": year_goals_list,
        "interventions": interventions,
        "interventions_list": interventions_list,
        "indicators": indicators,
        "indicators_list": indicators_list,
        "open_points": open_points,
        "pc_context": pc_context
    }

def format_project_context(data: dict) -> str:
    """Format project context for AI prompts"""
    p = data["project"]
    return f"""Titel: {p.get('titel', 'Onbekend')}
Domein: {p.get('domein', 'Onbekend')}
Periode: {p.get('periode', 'Onbekend')}
Doelgroepen: {p.get('doelgroepen', 'Onbekend')}
Probleemschets: {p.get('probleemschets', 'Niet ingevuld')}"""

def format_outcomes(outcomes: list) -> str:
    if not outcomes:
        return "Geen outcomes gedefinieerd."
    return "\n".join([f"- {o['statement']} (Doelgroep: {o.get('doelgroep', '?')}, Termijn: {o.get('termijn', '?')})" for o in outcomes])

def format_strategic_goals(strategic_goals: dict, outcomes: list) -> str:
    if not any(strategic_goals.values()):
        return "Geen strategische doelen gedefinieerd."
    lines = []
    for o in outcomes:
        goals = strategic_goals.get(o["id"], [])
        if goals:
            lines.append(f"\nBij outcome '{o['statement'][:50]}...':")
            for g in goals:
                lines.append(f"  - {g['statement']}")
    return "\n".join(lines) if lines else "Geen strategische doelen."

def format_year_goals_interventions(year_goals: dict, interventions: dict, strategic_goals_list: list) -> str:
    lines = []
    for sg in strategic_goals_list:
        ygs = year_goals.get(sg["id"], [])
        for yg in ygs:
            lines.append(f"\nJaardoel ({yg.get('year', '?')}): {yg['statement']}")
            ints = interventions.get(yg["id"], [])
            for i in ints:
                owner = f"{i.get('owner', '?')}" if i.get('owner') else "Eigenaar onbekend"
                budget = f", Budget: {i.get('budget_tag', '?')}" if i.get('budget_tag') else ""
                lines.append(f"  - Interventie: {i['statement']} ({owner}{budget})")
    return "\n".join(lines) if lines else "Geen jaardoelen of interventies gedefinieerd."

def format_indicators(indicators: dict, year_goals_list: list) -> str:
    lines = []
    for yg in year_goals_list:
        inds = indicators.get(yg["id"], [])
        for ind in inds:
            lines.append(f"- {ind.get('definition', 'Onbekend')} (Type: {ind.get('indicator_type', '?')}, Eenheid: {ind.get('unit', '?')}, Bron: {ind.get('source', '?')}, Frequentie: {ind.get('frequency', '?')})")
    return "\n".join(lines) if lines else "Geen indicatoren gedefinieerd."

def format_mechanisms(mechanisms: dict, strategic_goals_list: list) -> str:
    lines = []
    for sg in strategic_goals_list:
        mechs = mechanisms.get(sg["id"], [])
        for m in mechs:
            lines.append(f"- {m['statement']}")
            if m.get('assumptions'):
                lines.append(f"  Aannames: {m['assumptions']}")
            if m.get('risks'):
                lines.append(f"  Risico's: {m['risks']}")
    return "\n".join(lines) if lines else "Geen mechanismen gedefinieerd."

def format_open_points(open_points: list) -> str:
    open_pts = [p for p in open_points if p.get("status") == "open"]
    if not open_pts:
        return "Geen openstaande punten."
    return "\n".join([f"- [{p.get('severity', 'MEDIUM')}] {p.get('title', 'Onbekend')}: {p.get('question', '')}" for p in open_pts[:10]])

@api_router.post("/generate/multi", response_model=GenerateResponse)
async def generate_multi_output(request: GenerateRequest, user: dict = Depends(get_current_user)):
    """Generate multiple output types for a project"""
    data = await get_project_full_data(request.project_id, user["tenant_id"])
    if not data:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    outputs = {}
    open_points_remaining = [p for p in data["open_points"] if p.get("status") == "open"]
    
    # Prepare common context
    project_context = format_project_context(data)
    ambitie = data["wizard_data"].get("ambitie", {}).get("tekst", "Niet ingevuld")
    outcomes_text = format_outcomes(data["outcomes"])
    strategic_goals_text = format_strategic_goals(data["strategic_goals"], data["outcomes"])
    year_goals_interventions_text = format_year_goals_interventions(
        data["year_goals"], data["interventions"], data["strategic_goals_list"]
    )
    indicators_text = format_indicators(data["indicators"], data["year_goals_list"])
    mechanisms_text = format_mechanisms(data["mechanisms"], data["strategic_goals_list"])
    open_points_text = format_open_points(data["open_points"])
    pc = data["pc_context"]
    
    # Generate each requested output
    for output_type in request.output_types:
        try:
            if output_type == "management_summary":
                prompt = MANAGEMENT_SUMMARY_PROMPT.format(
                    project_context=project_context,
                    ambitie=ambitie,
                    outcomes=outcomes_text,
                    strategic_goals=strategic_goals_text,
                    year_goals_interventions=year_goals_interventions_text,
                    indicators=indicators_text,
                    open_points=open_points_text,
                    tone=request.tone,
                    detail_level=request.detail_level
                )
                
                chat = await get_llm_chat("Je bent een ervaren beleidsadviseur voor Nederlandse gemeenten.")
                response = await chat.send_message(UserMessage(text=prompt))
                
                outputs["management_summary"] = OutputResult(
                    type="management_summary",
                    status="success",
                    markdown=response,
                    html=markdown.markdown(response),
                    open_points_used=[p["id"] for p in open_points_remaining[:5]],
                    warnings=[]
                )
            
            elif output_type == "budget_policy_text":
                prompt = BUDGET_POLICY_PROMPT.format(
                    project_context=project_context,
                    domain=pc.get("domain", "Niet gekoppeld"),
                    program=pc.get("program", "Niet gekoppeld"),
                    subprogram=pc.get("subprogram", "Niet gekoppeld"),
                    policy_field=pc.get("policy_field", "Niet gekoppeld"),
                    department=pc.get("department", "Niet gekoppeld"),
                    pc_year=data["project"].get("pc_year", "Onbekend"),
                    ambitie=ambitie,
                    outcomes=outcomes_text,
                    strategic_goals=strategic_goals_text,
                    year_goals_interventions=year_goals_interventions_text,
                    indicators=indicators_text,
                    open_points=open_points_text,
                    tone=request.tone,
                    detail_level=request.detail_level
                )
                
                chat = await get_llm_chat("Je bent een P&C-adviseur voor Nederlandse gemeenten.")
                response = await chat.send_message(UserMessage(text=prompt))
                
                outputs["budget_policy_text"] = OutputResult(
                    type="budget_policy_text",
                    status="success",
                    markdown=response,
                    html=markdown.markdown(response),
                    data={"pc_blocks": {
                        "programma": pc.get("program"),
                        "jaarplan": f"Jaarplan {data['project'].get('pc_year', '')}",
                        "begroting": pc.get("domain")
                    }},
                    open_points_used=[p["id"] for p in open_points_remaining[:5]],
                    warnings=[] if pc.get("program") else ["P&C koppeling incompleet"]
                )
            
            elif output_type == "project_program_plan":
                prompt = PROJECT_PLAN_PROMPT.format(
                    project_context=project_context,
                    ambitie=ambitie,
                    outcomes=outcomes_text,
                    strategic_goals=strategic_goals_text,
                    year_goals_interventions=year_goals_interventions_text,
                    indicators=indicators_text,
                    mechanisms=mechanisms_text,
                    open_points=open_points_text,
                    tone=request.tone,
                    detail_level=request.detail_level
                )
                
                chat = await get_llm_chat("Je bent een programmamanager voor Nederlandse gemeenten.")
                response = await chat.send_message(UserMessage(text=prompt))
                
                outputs["project_program_plan"] = OutputResult(
                    type="project_program_plan",
                    status="success",
                    markdown=response,
                    html=markdown.markdown(response),
                    open_points_used=[p["id"] for p in open_points_remaining[:5]],
                    warnings=[]
                )
            
            elif output_type == "goal_tree_matrix":
                # Generate Excel data structure
                excel_data = {
                    "Doelenboom": [],
                    "Interventies": [],
                    "Indicatoren": [],
                    "PC_Mapping": []
                }
                
                # Populate Doelenboom tab
                for outcome in data["outcomes"]:
                    for sg in data["strategic_goals"].get(outcome["id"], []):
                        for yg in data["year_goals"].get(sg["id"], []):
                            mechs = data["mechanisms"].get(sg["id"], [])
                            mech_text = mechs[0]["statement"][:100] if mechs else ""
                            open_count = len([p for p in data["open_points"] if p.get("status") == "open"])
                            
                            excel_data["Doelenboom"].append({
                                "Domein": pc.get("domain", ""),
                                "Programma": pc.get("program", ""),
                                "Outcome_ID": outcome["id"][:8],
                                "Outcome_Tekst": outcome["statement"],
                                "StrategischDoel_ID": sg["id"][:8],
                                "StrategischDoel_Tekst": sg["statement"],
                                "Jaardoel_ID": yg["id"][:8],
                                "Jaardoel_Tekst": yg["statement"],
                                "Jaardoel_Jaar": yg.get("year", ""),
                                "Mechanisme": mech_text,
                                "Status": "OK",
                                "OpenPunten_Count": open_count
                            })
                
                # Populate Interventies tab
                for yg in data["year_goals_list"]:
                    for interv in data["interventions"].get(yg["id"], []):
                        excel_data["Interventies"].append({
                            "Jaar": yg.get("year", ""),
                            "Jaardoel_ID": yg["id"][:8],
                            "Jaardoel_Tekst": yg["statement"],
                            "Interventie_ID": interv["id"][:8],
                            "Interventie_Tekst": interv["statement"],
                            "Eigenaar_Afdeling": pc.get("department", ""),
                            "Eigenaar_Team": pc.get("team", ""),
                            "Budgettag": interv.get("budget_tag", ""),
                            "Start": interv.get("timeline", ""),
                            "Eind": ""
                        })
                
                # Populate Indicatoren tab
                for yg in data["year_goals_list"]:
                    for ind in data["indicators"].get(yg["id"], []):
                        excel_data["Indicatoren"].append({
                            "Jaar": yg.get("year", ""),
                            "Jaardoel_ID": yg["id"][:8],
                            "Jaardoel_Tekst": yg["statement"],
                            "Indicator_ID": ind["id"][:8],
                            "Indicator_Type": ind.get("indicator_type", ""),
                            "Definitie": ind.get("definition", ""),
                            "Eenheid": ind.get("unit", ""),
                            "Bron": ind.get("source", ""),
                            "Frequentie": ind.get("frequency", ""),
                            "Streefwaarde": ""
                        })
                
                # Populate PC_Mapping tab
                excel_data["PC_Mapping"].append({
                    "Project_ID": data["project"]["id"][:8],
                    "Domein": pc.get("domain", ""),
                    "Programma": pc.get("program", ""),
                    "Subprogramma": pc.get("subprogram", ""),
                    "Jaarplan_Doel": ambitie[:100] if ambitie else "",
                    "Begrotings_Doel": "",
                    "Doelenboom_IDs": ", ".join([o["id"][:8] for o in data["outcomes"]])
                })
                
                outputs["goal_tree_matrix"] = OutputResult(
                    type="goal_tree_matrix",
                    status="success",
                    data={"xlsx_schema": {"tabs": list(EXCEL_TABS_SCHEMA.keys()), "rows": excel_data}},
                    warnings=[]
                )
            
            elif output_type == "goal_tree_visual":
                mermaid_code = generate_mermaid_diagram(
                    data["outcomes"],
                    data["strategic_goals"],
                    data["year_goals"]
                )
                
                # Generate nodes/edges for React Flow
                nodes = []
                edges = []
                
                # Root node (Ambitie)
                nodes.append({
                    "id": "ambitie",
                    "type": "ambitie",
                    "position": {"x": 400, "y": 0},
                    "data": {"label": "Ambitie", "text": ambitie[:100] if ambitie else ""}
                })
                
                # Outcome nodes
                for i, outcome in enumerate(data["outcomes"]):
                    node_id = f"outcome_{outcome['id'][:8]}"
                    nodes.append({
                        "id": node_id,
                        "type": "outcome",
                        "position": {"x": i * 300, "y": 150},
                        "data": {"label": f"Outcome {i+1}", "text": outcome["statement"]}
                    })
                    edges.append({"id": f"e-ambitie-{node_id}", "source": "ambitie", "target": node_id})
                    
                    # Strategic goal nodes
                    for j, sg in enumerate(data["strategic_goals"].get(outcome["id"], [])):
                        sg_node_id = f"sg_{sg['id'][:8]}"
                        nodes.append({
                            "id": sg_node_id,
                            "type": "strategic_goal",
                            "position": {"x": i * 300 + j * 150, "y": 300},
                            "data": {"label": f"SD {j+1}", "text": sg["statement"]}
                        })
                        edges.append({"id": f"e-{node_id}-{sg_node_id}", "source": node_id, "target": sg_node_id})
                
                outputs["goal_tree_visual"] = OutputResult(
                    type="goal_tree_visual",
                    status="success",
                    data={
                        "mermaid": mermaid_code,
                        "nodes": nodes,
                        "edges": edges
                    },
                    warnings=[]
                )
        
        except Exception as e:
            logger.error(f"Generate error for {output_type}: {e}")
            outputs[output_type] = OutputResult(
                type=output_type,
                status="error",
                warnings=[str(e)]
            )
    
    return GenerateResponse(
        project_id=request.project_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
        outputs=outputs,
        open_points_remaining=[{"id": p["id"], "title": p.get("title", ""), "severity": p.get("severity", "MEDIUM")} for p in open_points_remaining],
        version="v1"
    )

@api_router.get("/generate/{project_id}/status")
async def get_generate_status(project_id: str, user: dict = Depends(get_current_user)):
    """Get generation readiness status for a project"""
    data = await get_project_full_data(project_id, user["tenant_id"])
    if not data:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    open_points = [p for p in data["open_points"] if p.get("status") == "open"]
    has_outcomes = len(data["outcomes"]) > 0
    has_strategic_goals = any(data["strategic_goals"].values())
    has_ambitie = bool(data["wizard_data"].get("ambitie", {}).get("tekst"))
    pc_complete = data["project"].get("pc_alignment_status") == "complete"
    
    # Determine overall status
    if not has_ambitie or not has_outcomes:
        status = "BLOKKADE"
        message = "Vul eerst ambitie en outcomes in"
    elif len(open_points) > 10 and any(p.get("severity") == "HIGH" for p in open_points):
        status = "WAARSCHUWING"
        message = f"{len(open_points)} open punten waarvan enkele HIGH priority"
    elif len(open_points) > 0:
        status = "WAARSCHUWING"
        message = f"{len(open_points)} open punten"
    else:
        status = "OK"
        message = "Klaar om te genereren"
    
    return {
        "project_id": project_id,
        "status": status,
        "message": message,
        "details": {
            "has_ambitie": has_ambitie,
            "has_outcomes": has_outcomes,
            "outcomes_count": len(data["outcomes"]),
            "has_strategic_goals": has_strategic_goals,
            "strategic_goals_count": len(data["strategic_goals_list"]),
            "year_goals_count": len(data["year_goals_list"]),
            "interventions_count": len(data["interventions_list"]),
            "indicators_count": len(data["indicators_list"]),
            "open_points_count": len(open_points),
            "open_points_high": len([p for p in open_points if p.get("severity") == "HIGH"]),
            "pc_complete": pc_complete
        },
        "available_outputs": list(EXPORT_FORMATS.keys())
    }

@api_router.post("/generate/{project_id}/export/{output_type}/{format}")
async def export_generated_output(
    project_id: str, 
    output_type: str, 
    format: str,
    user: dict = Depends(get_current_user)
):
    """Export a specific output in a specific format"""
    if output_type not in EXPORT_FORMATS:
        raise HTTPException(status_code=400, detail=f"Onbekend output type: {output_type}")
    if format not in EXPORT_FORMATS[output_type]:
        raise HTTPException(status_code=400, detail=f"Format {format} niet beschikbaar voor {output_type}")
    
    # Generate the output first
    request = GenerateRequest(
        project_id=project_id,
        output_types=[output_type],
        detail_level="standaard",
        tone="B2"
    )
    
    result = await generate_multi_output(request, user)
    output = result.outputs.get(output_type)
    
    if not output or output.status == "error":
        raise HTTPException(status_code=500, detail="Genereren mislukt")
    
    data = await get_project_full_data(project_id, user["tenant_id"])
    project = data["project"]
    
    if format == "json":
        return output.model_dump()
    
    elif format == "docx":
        # Create DOCX document
        doc = Document()
        
        # Title
        title = doc.add_heading(project["titel"], 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Metadata
        doc.add_paragraph(f"Gegenereerd: {datetime.now().strftime('%d-%m-%Y %H:%M')}")
        doc.add_paragraph(f"Type: {output_type.replace('_', ' ').title()}")
        doc.add_paragraph("")
        
        # Content - convert markdown to paragraphs
        if output.markdown:
            for line in output.markdown.split("\n"):
                if line.startswith("# "):
                    doc.add_heading(line[2:], level=1)
                elif line.startswith("## "):
                    doc.add_heading(line[3:], level=2)
                elif line.startswith("### "):
                    doc.add_heading(line[4:], level=3)
                elif line.startswith("- "):
                    doc.add_paragraph(line[2:], style='List Bullet')
                elif line.strip():
                    # Remove markdown formatting
                    clean_line = line.replace("**", "").replace("*", "")
                    doc.add_paragraph(clean_line)
        
        # Save to buffer
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        filename = f"{project['titel'][:30]}_{output_type}.docx"
        return Response(
            content=buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    
    elif format == "xlsx":
        if output_type != "goal_tree_matrix" or not output.data:
            raise HTTPException(status_code=400, detail="XLSX alleen beschikbaar voor goal_tree_matrix")
        
        wb = Workbook()
        
        # Header style
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        xlsx_data = output.data.get("xlsx_schema", {}).get("rows", {})
        
        for tab_idx, (tab_name, columns) in enumerate(EXCEL_TABS_SCHEMA.items()):
            if tab_idx == 0:
                ws = wb.active
                ws.title = tab_name
            else:
                ws = wb.create_sheet(title=tab_name)
            
            # Write headers
            for col_idx, col_name in enumerate(columns, 1):
                cell = ws.cell(row=1, column=col_idx, value=col_name)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = thin_border
                cell.alignment = Alignment(horizontal='center')
            
            # Write data
            rows = xlsx_data.get(tab_name, [])
            for row_idx, row_data in enumerate(rows, 2):
                for col_idx, col_name in enumerate(columns, 1):
                    # Convert column name to match dict keys
                    key = col_name
                    value = row_data.get(key, "")
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = thin_border
            
            # Adjust column widths
            for col_idx in range(1, len(columns) + 1):
                ws.column_dimensions[chr(64 + col_idx)].width = 20
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        filename = f"{project['titel'][:30]}_doelenboom.xlsx"
        return Response(
            content=buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    
    elif format in ["svg", "png"]:
        # Return mermaid code for client-side rendering
        if output_type == "goal_tree_visual" and output.data:
            return {
                "mermaid": output.data.get("mermaid", ""),
                "render_hint": f"Render as {format.upper()} using mermaid-js"
            }
        raise HTTPException(status_code=400, detail="Visualisatie data niet beschikbaar")
    
    elif format == "pdf":
        # Use existing PDF generation with the markdown content
        if not output.markdown:
            raise HTTPException(status_code=400, detail="Geen content om te exporteren")
        
        html_content = f"""<!DOCTYPE html>
<html lang="nl">
<head>
    <meta charset="UTF-8">
    <title>{project['titel']} - {output_type.replace('_', ' ').title()}</title>
    <style>
        @page {{ margin: 2cm; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; color: #1e293b; }}
        h1 {{ color: #1e3a8a; border-bottom: 2px solid #1e3a8a; padding-bottom: 10px; }}
        h2 {{ color: #1e3a8a; margin-top: 30px; }}
        h3 {{ color: #334155; }}
        ul {{ padding-left: 20px; }}
        li {{ margin: 5px 0; }}
        .meta {{ color: #64748b; font-size: 12px; margin-bottom: 20px; }}
    </style>
</head>
<body>
    <h1>{project['titel']}</h1>
    <div class="meta">
        Type: {output_type.replace('_', ' ').title()}<br>
        Gegenereerd: {datetime.now().strftime('%d %B %Y')}<br>
        {f"Programma: {data['pc_context'].get('program', '')}" if data['pc_context'].get('program') else ""}
    </div>
    {markdown.markdown(output.markdown)}
</body>
</html>"""
        
        from weasyprint import HTML
        pdf_bytes = HTML(string=html_content).write_pdf()
        
        filename = f"{project['titel'][:30]}_{output_type}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    
    raise HTTPException(status_code=400, detail=f"Onbekend format: {format}")

# ============== PDF EXPORT (Legacy) ==============

@api_router.get("/export/{project_id}/pdf")
async def export_pdf(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    # Get all data
    wizard_steps = await db.wizard_steps.find({"project_id": project_id}, {"_id": 0}).to_list(20)
    outcomes = await db.outcomes.find({"project_id": project_id}, {"_id": 0}).to_list(50)
    outcome_ids = [o["id"] for o in outcomes]
    strategic_goals = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    open_points = await db.open_points.find({"project_id": project_id}, {"_id": 0}).to_list(100)
    
    wizard_data = {step["step_key"]: step.get("data", {}) for step in wizard_steps}
    
    # Get P&C reference data names
    pc_context = {"domain": None, "policy_field": None, "department": None, "team": None, "program": None, "subprogram": None}
    if project.get("domain_id"):
        d = await db.domains.find_one({"id": project["domain_id"]}, {"_id": 0, "name": 1})
        pc_context["domain"] = d["name"] if d else None
    if project.get("policy_field_id"):
        pf = await db.policy_fields.find_one({"id": project["policy_field_id"]}, {"_id": 0, "name": 1})
        pc_context["policy_field"] = pf["name"] if pf else None
    if project.get("department_id"):
        dept = await db.departments.find_one({"id": project["department_id"]}, {"_id": 0, "name": 1})
        pc_context["department"] = dept["name"] if dept else None
    if project.get("team_id"):
        team = await db.teams.find_one({"id": project["team_id"]}, {"_id": 0, "name": 1})
        pc_context["team"] = team["name"] if team else None
    if project.get("program_id"):
        prog = await db.programs.find_one({"id": project["program_id"]}, {"_id": 0, "name": 1})
        pc_context["program"] = prog["name"] if prog else None
    if project.get("subprogram_id"):
        sub = await db.subprograms.find_one({"id": project["subprogram_id"]}, {"_id": 0, "name": 1})
        pc_context["subprogram"] = sub["name"] if sub else None
    
    pc_alignment_status = project.get("pc_alignment_status", "incomplete")
    pc_is_complete = pc_alignment_status == "complete"
    
    # Build P&C context HTML section
    pc_context_html = ""
    if pc_is_complete:
        pc_context_html = f"""
        <div class="pc-context">
            <h2>Gemeentelijke Context</h2>
            <table>
                <tr><th>Domein</th><td>{pc_context['domain'] or '-'}</td></tr>
                <tr><th>Beleidsveld</th><td>{pc_context['policy_field'] or '-'}</td></tr>
                <tr><th>Programma (P&C)</th><td>{pc_context['program'] or '-'}</td></tr>
                {f"<tr><th>Subprogramma</th><td>{pc_context['subprogram']}</td></tr>" if pc_context['subprogram'] else ""}
                <tr><th>Afdeling</th><td>{pc_context['department'] or '-'}</td></tr>
                {f"<tr><th>Team</th><td>{pc_context['team']}</td></tr>" if pc_context['team'] else ""}
                <tr><th>P&C Jaar</th><td>{project.get('pc_year') or '-'}</td></tr>
                <tr><th>Type</th><td>{project.get('pc_type') or '-'}</td></tr>
            </table>
        </div>
        """
    else:
        pc_context_html = """
        <div class="pc-warning">
            <h2>Gemeentelijke Context</h2>
            <p><strong>⚠️ P&C-koppeling: INCOMPLEET</strong></p>
            <p>Dit project mist de volledige P&C-metadata. Vul Stap A aan met domein, beleidsveld, programma en afdeling.</p>
        </div>
        """
    
    # Build HTML
    html_content = f"""<!DOCTYPE html>
<html lang="nl">
<head>
    <meta charset="UTF-8">
    <title>{project['titel']}</title>
    <style>
        @page {{ margin: 2cm; @bottom-center {{ content: "Pagina " counter(page) " van " counter(pages); }} }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; color: #1e293b; }}
        .title-page {{ text-align: center; padding-top: 200px; page-break-after: always; }}
        .title-page h1 {{ font-size: 32px; color: #1e3a8a; margin-bottom: 20px; }}
        .title-page .meta {{ color: #64748b; font-size: 14px; }}
        h1 {{ color: #1e3a8a; border-bottom: 2px solid #1e3a8a; padding-bottom: 10px; }}
        h2 {{ color: #1e3a8a; margin-top: 30px; }}
        h3 {{ color: #334155; }}
        .toc {{ page-break-after: always; }}
        .toc ul {{ list-style: none; padding: 0; }}
        .toc li {{ padding: 8px 0; border-bottom: 1px dotted #cbd5e1; }}
        .chapter {{ page-break-before: always; }}
        .chapter:first-of-type {{ page-break-before: avoid; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ border: 1px solid #e2e8f0; padding: 12px; text-align: left; }}
        th {{ background: #f1f5f9; color: #1e3a8a; width: 30%; }}
        .goal-tree {{ background: #f8fafc; padding: 20px; border-radius: 8px; margin: 20px 0; }}
        .goal-tree ul {{ padding-left: 20px; }}
        .open-point {{ background: #fef3c7; padding: 10px; margin: 10px 0; border-left: 4px solid #f59e0b; }}
        .open-point.resolved {{ background: #d1fae5; border-color: #059669; }}
        .badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; }}
        .badge-high {{ background: #fee2e2; color: #991b1b; }}
        .badge-medium {{ background: #fef3c7; color: #92400e; }}
        .badge-low {{ background: #e0f2fe; color: #075985; }}
        .pc-context {{ background: #f0fdf4; padding: 15px; border-radius: 8px; margin: 20px 0; border: 1px solid #86efac; }}
        .pc-warning {{ background: #fef9c3; padding: 15px; border-radius: 8px; margin: 20px 0; border: 1px solid #fde047; }}
        footer {{ text-align: center; color: #64748b; font-size: 10px; margin-top: 40px; }}
    </style>
</head>
<body>
    <!-- Title Page -->
    <div class="title-page">
        <h1>{project['titel']}</h1>
        <p class="meta">
            <strong>Organisatie:</strong> {user['organization']}<br>
            <strong>Domein:</strong> {project['domein']}<br>
            <strong>Periode:</strong> {project['periode']}<br>
            {f"<strong>Programma:</strong> {pc_context['program']}<br>" if pc_context['program'] else ""}
            <strong>Datum:</strong> {datetime.now().strftime('%d %B %Y')}<br>
            <strong>Document-ID:</strong> {project_id[:8]}
        </p>
    </div>
    
    <!-- Table of Contents -->
    <div class="toc">
        <h1>Inhoudsopgave</h1>
        <ul>
            <li>1. Managementsamenvatting</li>
            <li>2. Gemeentelijke Context (P&C)</li>
            <li>3. Context & Probleem</li>
            <li>4. Ambitie</li>
            <li>5. Outcomes</li>
            <li>6. Doelenboom</li>
            <li>7. Jaarplanmatrix</li>
            <li>8. Open Punten & Besluiten</li>
        </ul>
    </div>
    
    <!-- Chapter 1: Executive Summary -->
    <div class="chapter">
        <h1>1. Managementsamenvatting</h1>
        <p>Dit beleidsdocument beschrijft de doelenboom voor <strong>{project['titel']}</strong> 
        binnen het domein {project['domein']} voor de periode {project['periode']}.</p>
        {f"<p><strong>Programma:</strong> {pc_context['program']}</p>" if pc_context['program'] else ""}
        <p><strong>Doelgroepen:</strong> {project['doelgroepen']}</p>
        <p>De doelenboom bevat {len(outcomes)} outcome(s) en {len(strategic_goals)} strategische doelen.</p>
        {f"<p><strong>P&C Status:</strong> Volledig gekoppeld</p>" if pc_is_complete else "<p><strong>P&C Status:</strong> <em>Incompleet - metadata ontbreekt</em></p>"}
    </div>
    
    <!-- Chapter 2: Gemeentelijke Context (P&C) -->
    <div class="chapter">
        <h1>2. Gemeentelijke Context (P&C)</h1>
        {pc_context_html}
    </div>
    
    <!-- Chapter 3: Context -->
    <div class="chapter">
        <h1>3. Context & Probleem</h1>
        <h2>Probleemschets</h2>
        <p>{project['probleemschets']}</p>
        <h2>Doelgroepen</h2>
        <p>{project['doelgroepen']}</p>
    </div>
    
    <!-- Chapter 4: Ambitie -->
    <div class="chapter">
        <h1>4. Ambitie</h1>
        <p>{wizard_data.get('ambitie', {}).get('tekst', '[Nog in te vullen]')}</p>
    </div>
    
    <!-- Chapter 5: Outcomes -->
    <div class="chapter">
        <h1>5. Outcomes</h1>
        {''.join([f'''
        <div style="margin: 20px 0; padding: 15px; background: #f8fafc; border-radius: 8px;">
            <h3>Outcome {i+1}</h3>
            <p><strong>Statement:</strong> {o['statement']}</p>
            <p><strong>Doelgroep:</strong> {o['doelgroep']} | <strong>Termijn:</strong> {o['termijn']}</p>
        </div>
        ''' for i, o in enumerate(outcomes)])}
    </div>
    
    <!-- Chapter 6: Goal Tree -->
    <div class="chapter">
        <h1>6. Doelenboom</h1>
        <div class="goal-tree">
            <p><strong>Ambitie:</strong> {wizard_data.get('ambitie', {}).get('tekst', '[Nog in te vullen]')[:200]}...</p>
            <ul>
            {''.join([f'''
                <li>
                    <strong>Outcome {i+1}:</strong> {o['statement']}
                    <ul>
                    {''.join([f"<li>Strategisch doel: {g['statement']}</li>" for g in strategic_goals if g['outcome_id'] == o['id']])}
                    </ul>
                </li>
            ''' for i, o in enumerate(outcomes)])}
            </ul>
        </div>
    </div>
    
    <!-- Chapter 7: Year Plan Matrix -->
    <div class="chapter">
        <h1>7. Jaarplanmatrix</h1>
        <table>
            <thead>
                <tr>
                    <th>Outcome</th>
                    <th>Strategisch Doel</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
            {''.join([f'''
                <tr>
                    <td>{o['statement'][:50]}...</td>
                    <td>{'<br>'.join([g['statement'][:40]+'...' for g in strategic_goals if g['outcome_id'] == o['id']])}</td>
                    <td>In uitvoering</td>
                </tr>
            ''' for o in outcomes])}
            </tbody>
        </table>
    </div>
    
    <!-- Chapter 8: Open Points -->
    <div class="chapter">
        <h1>8. Open Punten & Besluiten</h1>
        {''.join([f'''
        <div class="open-point {'resolved' if p['status'] != 'open' else ''}">
            <strong>{p['title']}</strong>
            <span class="badge badge-{p['severity'].lower()}">{p['severity']}</span>
            <p>{p['question']}</p>
            <p><strong>Status:</strong> {p['status']}</p>
            {f"<p><strong>Besluit:</strong> {p.get('resolution_text', '')}</p>" if p.get('resolution_text') else ''}
        </div>
        ''' for p in open_points]) if open_points else '<p>Geen open punten.</p>'}
    </div>
    
    <footer>
        <p>Gegenereerd door Policy Goal-Tree Wizard | {datetime.now().strftime('%d-%m-%Y %H:%M')}</p>
    </footer>
</body>
</html>"""
    
    # Generate PDF using WeasyPrint
    try:
        from weasyprint import HTML
        pdf_buffer = io.BytesIO()
        HTML(string=html_content).write_pdf(pdf_buffer)
        pdf_buffer.seek(0)
        
        filename = f"{project['titel'].replace(' ', '_')}_beleidsdocument.pdf"
        
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"PDF generation error: {e}")
        raise HTTPException(status_code=500, detail="PDF generatie mislukt")

# ============== JSON EXPORT ==============

@api_router.get("/export/{project_id}/json")
async def export_json(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    wizard_steps = await db.wizard_steps.find({"project_id": project_id}, {"_id": 0}).to_list(20)
    outcomes = await db.outcomes.find({"project_id": project_id}, {"_id": 0}).to_list(50)
    outcome_ids = [o["id"] for o in outcomes]
    strategic_goals = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    open_points = await db.open_points.find({"project_id": project_id}, {"_id": 0}).to_list(100)
    validation_runs = await db.validation_runs.find({"project_id": project_id}, {"_id": 0}).sort("created_at", -1).to_list(20)
    
    return {
        "export_version": "2.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "project": project,
        "wizard_data": {step["step_key"]: step.get("data", {}) for step in wizard_steps},
        "outcomes": outcomes,
        "strategic_goals": strategic_goals,
        "open_points": open_points,
        "validation_history": validation_runs
    }

# ============== STEP HINTS ==============

@api_router.get("/wizard/hints")
async def get_step_hints():
    return STEP_HINTS

# ============== ADMIN: P&C REFERENCE DATA ==============

# --- Domains ---
@api_router.get("/admin/domains", response_model=List[DomainResponse])
async def get_domains(user: dict = Depends(get_current_user)):
    domains = await db.domains.find({"tenant_id": user["tenant_id"]}, {"_id": 0}).sort("order", 1).to_list(100)
    return [DomainResponse(**d) for d in domains]

@api_router.post("/admin/domains", response_model=DomainResponse)
async def create_domain(data: DomainCreate, user: dict = Depends(get_current_user)):
    domain_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": domain_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.domains.insert_one(doc)
    return DomainResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/domains/{domain_id}")
async def delete_domain(domain_id: str, user: dict = Depends(get_current_user)):
    result = await db.domains.delete_one({"id": domain_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Domein niet gevonden")
    # Also delete related policy fields
    await db.policy_fields.delete_many({"domain_id": domain_id, "tenant_id": user["tenant_id"]})
    return {"message": "Domein verwijderd"}

# --- Policy Fields ---
@api_router.get("/admin/policy-fields", response_model=List[PolicyFieldResponse])
async def get_policy_fields(domain_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"tenant_id": user["tenant_id"]}
    if domain_id:
        query["domain_id"] = domain_id
    fields = await db.policy_fields.find(query, {"_id": 0}).sort("order", 1).to_list(200)
    return [PolicyFieldResponse(**f) for f in fields]

@api_router.post("/admin/policy-fields", response_model=PolicyFieldResponse)
async def create_policy_field(data: PolicyFieldCreate, user: dict = Depends(get_current_user)):
    field_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": field_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.policy_fields.insert_one(doc)
    return PolicyFieldResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/policy-fields/{field_id}")
async def delete_policy_field(field_id: str, user: dict = Depends(get_current_user)):
    result = await db.policy_fields.delete_one({"id": field_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Beleidsveld niet gevonden")
    return {"message": "Beleidsveld verwijderd"}

# --- Departments ---
@api_router.get("/admin/departments", response_model=List[DepartmentResponse])
async def get_departments(user: dict = Depends(get_current_user)):
    depts = await db.departments.find({"tenant_id": user["tenant_id"]}, {"_id": 0}).sort("order", 1).to_list(100)
    return [DepartmentResponse(**d) for d in depts]

@api_router.post("/admin/departments", response_model=DepartmentResponse)
async def create_department(data: DepartmentCreate, user: dict = Depends(get_current_user)):
    dept_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": dept_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.departments.insert_one(doc)
    return DepartmentResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/departments/{dept_id}")
async def delete_department(dept_id: str, user: dict = Depends(get_current_user)):
    result = await db.departments.delete_one({"id": dept_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Afdeling niet gevonden")
    await db.teams.delete_many({"department_id": dept_id, "tenant_id": user["tenant_id"]})
    return {"message": "Afdeling verwijderd"}

# --- Teams ---
@api_router.get("/admin/teams", response_model=List[TeamResponse])
async def get_teams(department_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"tenant_id": user["tenant_id"]}
    if department_id:
        query["department_id"] = department_id
    teams = await db.teams.find(query, {"_id": 0}).sort("order", 1).to_list(200)
    return [TeamResponse(**t) for t in teams]

@api_router.post("/admin/teams", response_model=TeamResponse)
async def create_team(data: TeamCreate, user: dict = Depends(get_current_user)):
    team_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": team_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.teams.insert_one(doc)
    return TeamResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/teams/{team_id}")
async def delete_team(team_id: str, user: dict = Depends(get_current_user)):
    result = await db.teams.delete_one({"id": team_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Team niet gevonden")
    return {"message": "Team verwijderd"}

# --- Programs ---
@api_router.get("/admin/programs", response_model=List[ProgramResponse])
async def get_programs(user: dict = Depends(get_current_user)):
    progs = await db.programs.find({"tenant_id": user["tenant_id"]}, {"_id": 0}).sort("order", 1).to_list(100)
    return [ProgramResponse(**p) for p in progs]

@api_router.post("/admin/programs", response_model=ProgramResponse)
async def create_program(data: ProgramCreate, user: dict = Depends(get_current_user)):
    prog_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": prog_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.programs.insert_one(doc)
    return ProgramResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/programs/{prog_id}")
async def delete_program(prog_id: str, user: dict = Depends(get_current_user)):
    result = await db.programs.delete_one({"id": prog_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Programma niet gevonden")
    await db.subprograms.delete_many({"program_id": prog_id, "tenant_id": user["tenant_id"]})
    return {"message": "Programma verwijderd"}

# --- SubPrograms ---
@api_router.get("/admin/subprograms", response_model=List[SubProgramResponse])
async def get_subprograms(program_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"tenant_id": user["tenant_id"]}
    if program_id:
        query["program_id"] = program_id
    subs = await db.subprograms.find(query, {"_id": 0}).sort("order", 1).to_list(200)
    return [SubProgramResponse(**s) for s in subs]

@api_router.post("/admin/subprograms", response_model=SubProgramResponse)
async def create_subprogram(data: SubProgramCreate, user: dict = Depends(get_current_user)):
    sub_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": sub_id, "tenant_id": user["tenant_id"], **data.model_dump(), "created_at": now}
    await db.subprograms.insert_one(doc)
    return SubProgramResponse(**{k: v for k, v in doc.items() if k != "_id"})

@api_router.delete("/admin/subprograms/{sub_id}")
async def delete_subprogram(sub_id: str, user: dict = Depends(get_current_user)):
    result = await db.subprograms.delete_one({"id": sub_id, "tenant_id": user["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subprogramma niet gevonden")
    return {"message": "Subprogramma verwijderd"}

# --- Seed Data ---
class SeedDataRequest(BaseModel):
    include_seed_data: bool = True

@api_router.post("/admin/seed-data")
async def seed_reference_data(request: SeedDataRequest, user: dict = Depends(get_current_user)):
    """Seed the database with standard Dutch municipal reference data"""
    if not request.include_seed_data:
        return {"message": "Geen seeddata geladen", "seeded": False}
    
    tenant_id = user["tenant_id"]
    now = datetime.now(timezone.utc).isoformat()
    
    # Check if already seeded
    existing = await db.domains.find_one({"tenant_id": tenant_id})
    if existing:
        return {"message": "Referentiedata bestaat al voor deze tenant", "seeded": False}
    
    domain_map = {}
    dept_map = {}
    prog_map = {}
    
    # Seed Domains
    for d in SEED_DOMAINS:
        domain_id = str(uuid.uuid4())
        domain_map[d["name"]] = domain_id
        await db.domains.insert_one({"id": domain_id, "tenant_id": tenant_id, **d, "created_at": now})
    
    # Seed Policy Fields
    for domain_name, fields in SEED_POLICY_FIELDS.items():
        domain_id = domain_map.get(domain_name)
        if domain_id:
            for f in fields:
                field_id = str(uuid.uuid4())
                await db.policy_fields.insert_one({
                    "id": field_id, "tenant_id": tenant_id, "domain_id": domain_id, **f, "created_at": now
                })
    
    # Seed Departments
    for d in SEED_DEPARTMENTS:
        dept_id = str(uuid.uuid4())
        dept_map[d["name"]] = dept_id
        await db.departments.insert_one({"id": dept_id, "tenant_id": tenant_id, **d, "created_at": now})
    
    # Seed Teams
    for dept_name, teams in SEED_TEAMS.items():
        dept_id = dept_map.get(dept_name)
        if dept_id:
            for t in teams:
                team_id = str(uuid.uuid4())
                await db.teams.insert_one({
                    "id": team_id, "tenant_id": tenant_id, "department_id": dept_id, **t, "created_at": now
                })
    
    # Seed Programs
    for p in SEED_PROGRAMS:
        prog_id = str(uuid.uuid4())
        prog_map[p["name"]] = prog_id
        await db.programs.insert_one({"id": prog_id, "tenant_id": tenant_id, **p, "created_at": now})
    
    # Seed SubPrograms
    for prog_name, subs in SEED_SUBPROGRAMS.items():
        prog_id = prog_map.get(prog_name)
        if prog_id:
            for s in subs:
                sub_id = str(uuid.uuid4())
                await db.subprograms.insert_one({
                    "id": sub_id, "tenant_id": tenant_id, "program_id": prog_id, **s, "created_at": now
                })
    
    logger.info(f"Seeded reference data for tenant {tenant_id}")
    return {
        "message": "Referentiedata geladen",
        "seeded": True,
        "counts": {
            "domains": len(SEED_DOMAINS),
            "policy_fields": sum(len(v) for v in SEED_POLICY_FIELDS.values()),
            "departments": len(SEED_DEPARTMENTS),
            "teams": sum(len(v) for v in SEED_TEAMS.values()),
            "programs": len(SEED_PROGRAMS),
            "subprograms": sum(len(v) for v in SEED_SUBPROGRAMS.values())
        }
    }

# --- Migration: Add P&C fields to existing projects ---
@api_router.post("/admin/migrate-projects")
async def migrate_projects_pc_fields(user: dict = Depends(get_current_user)):
    """Add P&C fields to existing projects that don't have them"""
    result = await db.projects.update_many(
        {"tenant_id": user["tenant_id"], "pc_alignment_status": {"$exists": False}},
        {"$set": {
            "domain_id": None,
            "policy_field_id": None,
            "department_id": None,
            "team_id": None,
            "program_id": None,
            "subprogram_id": None,
            "pc_year": None,
            "pc_type": None,
            "pc_relations": [],
            "pc_alignment_status": PC_ALIGNMENT_INCOMPLETE
        }}
    )
    return {
        "message": f"Migratie voltooid",
        "migrated_projects": result.modified_count
    }

# --- P&C Alignment Check ---
@api_router.get("/projects/{project_id}/pc-status")
async def get_project_pc_status(project_id: str, user: dict = Depends(get_current_user)):
    """Get detailed P&C alignment status for a project"""
    project = await db.projects.find_one(
        {"id": project_id, "tenant_id": user["tenant_id"]},
        {"_id": 0}
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    missing_fields = []
    pc_field_labels = {
        "domain_id": "Domein",
        "policy_field_id": "Beleidsveld",
        "department_id": "Afdeling",
        "program_id": "Programma"
    }
    
    for field, label in pc_field_labels.items():
        if not project.get(field):
            missing_fields.append(label)
    
    # Get names for filled fields
    filled_info = {}
    if project.get("domain_id"):
        domain = await db.domains.find_one({"id": project["domain_id"]}, {"_id": 0, "name": 1})
        filled_info["domain"] = domain["name"] if domain else "Onbekend"
    if project.get("policy_field_id"):
        pf = await db.policy_fields.find_one({"id": project["policy_field_id"]}, {"_id": 0, "name": 1})
        filled_info["policy_field"] = pf["name"] if pf else "Onbekend"
    if project.get("department_id"):
        dept = await db.departments.find_one({"id": project["department_id"]}, {"_id": 0, "name": 1})
        filled_info["department"] = dept["name"] if dept else "Onbekend"
    if project.get("team_id"):
        team = await db.teams.find_one({"id": project["team_id"]}, {"_id": 0, "name": 1})
        filled_info["team"] = team["name"] if team else "Onbekend"
    if project.get("program_id"):
        prog = await db.programs.find_one({"id": project["program_id"]}, {"_id": 0, "name": 1})
        filled_info["program"] = prog["name"] if prog else "Onbekend"
    if project.get("subprogram_id"):
        sub = await db.subprograms.find_one({"id": project["subprogram_id"]}, {"_id": 0, "name": 1})
        filled_info["subprogram"] = sub["name"] if sub else "Onbekend"
    
    return {
        "project_id": project_id,
        "pc_alignment_status": project.get("pc_alignment_status", PC_ALIGNMENT_INCOMPLETE),
        "is_complete": len(missing_fields) == 0,
        "missing_fields": missing_fields,
        "filled_info": filled_info,
        "pc_year": project.get("pc_year"),
        "pc_type": project.get("pc_type"),
        "pc_relations": project.get("pc_relations", [])
    }

# ============== HEALTH CHECK ==============

@api_router.get("/")
async def root():
    return {"message": "Policy Goal-Tree Wizard API", "version": "3.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include router and middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
