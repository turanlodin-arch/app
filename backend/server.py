from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Literal
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
from emergentintegrations.llm.chat import LlmChat, UserMessage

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
app = FastAPI(title="Policy Goal-Tree Wizard API")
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

class ProjectUpdate(BaseModel):
    titel: Optional[str] = None
    domein: Optional[str] = None
    periode: Optional[str] = None
    doelgroepen: Optional[str] = None
    probleemschets: Optional[str] = None
    status: Optional[Literal["concept", "in_progress", "completed"]] = None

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
    created_at: str
    updated_at: str

class AmbitieData(BaseModel):
    tekst: str
    ai_samenvatting: Optional[str] = None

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

class WizardStepSave(BaseModel):
    project_id: str
    step_key: str
    data: dict

class AIValidationRequest(BaseModel):
    project_id: str
    step_key: str
    content: str
    context: Optional[dict] = None

class AIValidationResponse(BaseModel):
    score: int
    label: Literal["OK", "WAARSCHUWING", "BLOKKADE"]
    issues: List[dict]
    rewritten_candidate: Optional[str] = None
    open_points: List[str]

class AICoachRequest(BaseModel):
    project_id: str
    step_key: str
    content: str
    context: Optional[dict] = None

class GenerateDocumentRequest(BaseModel):
    project_id: str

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
    
    # Clean up related data
    await db.wizard_steps.delete_many({"project_id": project_id})
    await db.outcomes.delete_many({"project_id": project_id})
    await db.strategic_goals.delete_many({"project_id": project_id})
    
    return {"message": "Project verwijderd"}

# ============== WIZARD STEP ROUTES ==============

@api_router.post("/wizard/save")
async def save_wizard_step(step_data: WizardStepSave, user: dict = Depends(get_current_user)):
    # Verify project ownership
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
    wizard_data = {step["step_key"]: step["data"] for step in steps}
    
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

# ============== AI ROUTES ==============

async def get_llm_chat(system_message: str) -> LlmChat:
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    chat = LlmChat(
        api_key=api_key,
        session_id=str(uuid.uuid4()),
        system_message=system_message
    )
    chat.with_model("openai", "gpt-5.2")
    return chat

@api_router.post("/ai/coach")
async def ai_coach(request: AICoachRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    step_prompts = {
        "ambitie": "Je bent een beleidscoach voor Nederlandse gemeenten. Analyseer de ambitie en geef constructieve feedback. Vat samen in 3-5 zinnen. Check: geen interventies genoemd? Voldoende concreet? Doelgroep benoemd?",
        "outcome": "Je bent een beleidscoach. Analyseer deze outcome op: actie-woorden die vermeden moeten worden (versterken, stimuleren, faciliteren, inzetten, optimaliseren - geef feedback om dit leefwereldverandering te maken), ontbrekende doelgroep/tijd, outcome die eigenlijk output is.",
        "strategisch_doel": "Je bent een beleidscoach. Analyseer dit strategisch doel op: overlap met andere doelen, juiste hiërarchie, te abstract of te laag niveau."
    }
    
    system_message = step_prompts.get(request.step_key, "Je bent een behulpzame beleidscoach voor Nederlandse gemeenten. Geef constructieve feedback.")
    
    try:
        chat = await get_llm_chat(system_message)
        context_str = f"\n\nContext: {request.context}" if request.context else ""
        user_message = UserMessage(text=f"Beoordeel de volgende tekst en geef feedback:\n\n{request.content}{context_str}")
        response = await chat.send_message(user_message)
        
        return {"feedback": response, "step_key": request.step_key}
    except Exception as e:
        logger.error(f"AI Coach error: {e}")
        raise HTTPException(status_code=500, detail="AI Coach tijdelijk niet beschikbaar")

@api_router.post("/ai/validate", response_model=AIValidationResponse)
async def ai_validate(request: AIValidationRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    system_message = """Je bent een strikte beleidsvalidator voor Nederlandse gemeenten. 
Je moet EXACT dit JSON-formaat teruggeven, niets anders:
{
  "score": 0-100,
  "label": "OK" | "WAARSCHUWING" | "BLOKKADE",
  "issues": [
    {
      "type": "STRUCTUUR" | "TAAL" | "MEETBAARHEID" | "CONSISTENTIE" | "HIERARCHIE" | "PRIVACY",
      "severity": "LOW" | "MEDIUM" | "HIGH",
      "message": "Korte feedback",
      "fix_suggestion": "Concrete verbeteractie"
    }
  ],
  "rewritten_candidate": "Optioneel: verbeterde versie",
  "open_points": ["Wat ontbreekt nog?"]
}

Regels:
- issues max 3 items
- label BLOKKADE alleen bij ernstige problemen (bijv. outcome mist doelgroep/termijn)
- rewritten_candidate mag niet inhoud toevoegen
- Gebruik uitsluitend user-provided content
- Als info ontbreekt: markeer als open_point, verzin niet"""

    try:
        chat = await get_llm_chat(system_message)
        context_str = f"\n\nContext: {request.context}" if request.context else ""
        user_message = UserMessage(text=f"Valideer voor stap '{request.step_key}':\n\n{request.content}{context_str}")
        response = await chat.send_message(user_message)
        
        # Parse JSON from response
        import json
        try:
            # Try to extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                result = json.loads(json_str)
                return AIValidationResponse(
                    score=result.get("score", 50),
                    label=result.get("label", "WAARSCHUWING"),
                    issues=result.get("issues", [])[:3],
                    rewritten_candidate=result.get("rewritten_candidate"),
                    open_points=result.get("open_points", [])
                )
        except json.JSONDecodeError:
            pass
        
        # Fallback response
        return AIValidationResponse(
            score=50,
            label="WAARSCHUWING",
            issues=[{"type": "STRUCTUUR", "severity": "MEDIUM", "message": "Validatie kon niet worden voltooid", "fix_suggestion": "Probeer opnieuw"}],
            rewritten_candidate=None,
            open_points=["AI validatie niet volledig uitgevoerd"]
        )
    except Exception as e:
        logger.error(f"AI Validate error: {e}")
        raise HTTPException(status_code=500, detail="AI Validator tijdelijk niet beschikbaar")

@api_router.post("/ai/generate")
async def ai_generate_document(request: GenerateDocumentRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": request.project_id, "tenant_id": user["tenant_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    # Gather all project data
    wizard_steps = await db.wizard_steps.find({"project_id": request.project_id}, {"_id": 0}).to_list(20)
    outcomes = await db.outcomes.find({"project_id": request.project_id}, {"_id": 0}).to_list(50)
    
    outcome_ids = [o["id"] for o in outcomes]
    strategic_goals = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    
    system_message = """Je bent een beleidsdocument-generator voor Nederlandse gemeenten.
Genereer op basis van de aangeleverde data:
1. Een doelenboom (hiërarchisch overzicht)
2. Een beleidsmatige samenvatting (notastijl, max 500 woorden)
3. Een onduidelijkhedenlijst (open punten)

Regels:
- Gebruik uitsluitend user-provided content
- Als info ontbreekt: markeer als OPEN PUNT, vul niet aan
- Geen cijfers, bronnen, wetten of feiten bedenken

Geef output als JSON met keys: goal_tree, executive_summary, open_points"""

    project_context = {
        "project": project,
        "wizard_data": {step["step_key"]: step["data"] for step in wizard_steps},
        "outcomes": outcomes,
        "strategic_goals": strategic_goals
    }
    
    try:
        chat = await get_llm_chat(system_message)
        import json
        user_message = UserMessage(text=f"Genereer een beleidsdocument voor:\n\n{json.dumps(project_context, ensure_ascii=False, indent=2)}")
        response = await chat.send_message(user_message)
        
        # Try to parse JSON
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                result = json.loads(response[json_start:json_end])
                return {
                    "project_id": request.project_id,
                    "goal_tree": result.get("goal_tree", {}),
                    "executive_summary": result.get("executive_summary", ""),
                    "open_points": result.get("open_points", []),
                    "raw_data": project_context,
                    "generated_at": datetime.now(timezone.utc).isoformat()
                }
        except json.JSONDecodeError:
            pass
        
        return {
            "project_id": request.project_id,
            "goal_tree": {},
            "executive_summary": response,
            "open_points": ["Document generatie niet volledig gelukt"],
            "raw_data": project_context,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"AI Generate error: {e}")
        raise HTTPException(status_code=500, detail="Document generator tijdelijk niet beschikbaar")

# ============== EXPORT ROUTES ==============

@api_router.get("/export/{project_id}/json")
async def export_json(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "tenant_id": user["tenant_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project niet gevonden")
    
    wizard_steps = await db.wizard_steps.find({"project_id": project_id}, {"_id": 0}).to_list(20)
    outcomes = await db.outcomes.find({"project_id": project_id}, {"_id": 0}).to_list(50)
    outcome_ids = [o["id"] for o in outcomes]
    strategic_goals = await db.strategic_goals.find({"outcome_id": {"$in": outcome_ids}}, {"_id": 0}).to_list(100)
    
    return {
        "export_version": "1.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "project": project,
        "wizard_data": {step["step_key"]: step["data"] for step in wizard_steps},
        "outcomes": outcomes,
        "strategic_goals": strategic_goals
    }

# ============== HEALTH CHECK ==============

@api_router.get("/")
async def root():
    return {"message": "Policy Goal-Tree Wizard API", "version": "1.0.0"}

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
