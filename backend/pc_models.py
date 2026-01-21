"""
P&C (Planning & Control) Models and Reference Data
For municipal information structure integration
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime

# ============== REFERENCE DATA MODELS ==============

class DomainBase(BaseModel):
    name: str
    description: Optional[str] = None
    order: int = 0

class DomainCreate(DomainBase):
    pass

class DomainResponse(DomainBase):
    id: str
    tenant_id: str
    created_at: str

class PolicyFieldBase(BaseModel):
    domain_id: str
    name: str
    description: Optional[str] = None
    order: int = 0

class PolicyFieldCreate(PolicyFieldBase):
    pass

class PolicyFieldResponse(PolicyFieldBase):
    id: str
    tenant_id: str
    created_at: str

class DepartmentBase(BaseModel):
    name: str
    description: Optional[str] = None
    order: int = 0

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentResponse(DepartmentBase):
    id: str
    tenant_id: str
    created_at: str

class TeamBase(BaseModel):
    department_id: str
    name: str
    description: Optional[str] = None
    order: int = 0

class TeamCreate(TeamBase):
    pass

class TeamResponse(TeamBase):
    id: str
    tenant_id: str
    created_at: str

class ProgramBase(BaseModel):
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    order: int = 0

class ProgramCreate(ProgramBase):
    pass

class ProgramResponse(ProgramBase):
    id: str
    tenant_id: str
    created_at: str

class SubProgramBase(BaseModel):
    program_id: str
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    order: int = 0

class SubProgramCreate(SubProgramBase):
    pass

class SubProgramResponse(SubProgramBase):
    id: str
    tenant_id: str
    created_at: str

class BudgetItemBase(BaseModel):
    program_id: str
    code: str
    name: str
    description: Optional[str] = None
    taakveld: Optional[str] = None

class BudgetItemCreate(BudgetItemBase):
    pass

class BudgetItemResponse(BudgetItemBase):
    id: str
    tenant_id: str
    created_at: str

# ============== EXTENDED PROJECT P&C FIELDS ==============

class ProjectPCMetadata(BaseModel):
    """P&C metadata for projects"""
    domain_id: Optional[str] = None
    policy_field_id: Optional[str] = None
    department_id: Optional[str] = None
    team_id: Optional[str] = None
    program_id: Optional[str] = None
    subprogram_id: Optional[str] = None
    pc_year: Optional[int] = None
    pc_type: Optional[Literal["begroting", "jaarplan", "programma", "project"]] = None
    pc_relations: Optional[List[Literal["begroting", "jaarplan", "programmaplan", "projectplan"]]] = None

class ProjectPCUpdate(BaseModel):
    """Update P&C fields for a project"""
    domain_id: Optional[str] = None
    policy_field_id: Optional[str] = None
    department_id: Optional[str] = None
    team_id: Optional[str] = None
    program_id: Optional[str] = None
    subprogram_id: Optional[str] = None
    pc_year: Optional[int] = None
    pc_type: Optional[Literal["begroting", "jaarplan", "programma", "project"]] = None
    pc_relations: Optional[List[str]] = None

# ============== SEED DATA ==============

SEED_DOMAINS = [
    {"name": "Sociaal Domein", "description": "Jeugd, Wmo, Participatie, Schulden", "order": 1},
    {"name": "Fysiek Domein", "description": "Ruimte, Wonen, Mobiliteit, Milieu", "order": 2},
    {"name": "Veiligheid", "description": "Openbare orde, Handhaving, Crisisbeheersing", "order": 3},
    {"name": "Bedrijfsvoering", "description": "Financiën, HR, ICT, Juridisch", "order": 4},
    {"name": "Bestuur & Dienstverlening", "description": "Burgerzaken, Communicatie, Bestuurlijke zaken", "order": 5},
]

SEED_POLICY_FIELDS = {
    "Sociaal Domein": [
        {"name": "Jeugd", "description": "Jeugdhulp, Jeugdbescherming, Preventie", "order": 1},
        {"name": "Wmo", "description": "Maatschappelijke ondersteuning, Hulp bij huishouden", "order": 2},
        {"name": "Schulddienstverlening", "description": "Schuldhulp, Vroegsignalering, Budgetbeheer", "order": 3},
        {"name": "Beschermd Wonen", "description": "BW, Maatschappelijke opvang", "order": 4},
        {"name": "Participatie & Werk", "description": "Re-integratie, Sociale werkvoorziening", "order": 5},
        {"name": "Preventie & Gezondheid", "description": "GGD, Preventie, Gezond leven", "order": 6},
        {"name": "Zorg & Veiligheid", "description": "Veilig Thuis, Bemoeizorg", "order": 7},
    ],
    "Fysiek Domein": [
        {"name": "Ruimtelijke Ordening", "description": "Bestemmingsplannen, Omgevingsvisie", "order": 1},
        {"name": "Wonen", "description": "Woningbouw, Huisvesting", "order": 2},
        {"name": "Mobiliteit & Verkeer", "description": "Infrastructuur, OV, Parkeren", "order": 3},
        {"name": "Milieu & Duurzaamheid", "description": "Energietransitie, Klimaat, Afval", "order": 4},
        {"name": "Groen & Water", "description": "Openbare ruimte, Beheer", "order": 5},
    ],
    "Veiligheid": [
        {"name": "Openbare Orde", "description": "Handhaving, Toezicht", "order": 1},
        {"name": "Crisisbeheersing", "description": "Rampenbestrijding, Noodopvang", "order": 2},
        {"name": "Ondermijning", "description": "Aanpak criminele ondermijning", "order": 3},
    ],
    "Bedrijfsvoering": [
        {"name": "Financiën", "description": "Begroting, Verantwoording", "order": 1},
        {"name": "Personeel & Organisatie", "description": "HR, Opleiding", "order": 2},
        {"name": "ICT & Informatievoorziening", "description": "Digitalisering, Privacy", "order": 3},
        {"name": "Inkoop & Contractmanagement", "description": "Aanbestedingen", "order": 4},
    ],
    "Bestuur & Dienstverlening": [
        {"name": "Burgerzaken", "description": "BRP, Verkiezingen", "order": 1},
        {"name": "Klantcontact", "description": "KCC, Dienstverlening", "order": 2},
        {"name": "Communicatie", "description": "Voorlichting, Participatie", "order": 3},
    ],
}

SEED_DEPARTMENTS = [
    {"name": "Afdeling Sociaal", "description": "Sociaal Domein uitvoering", "order": 1},
    {"name": "Afdeling Ruimte", "description": "Fysiek Domein uitvoering", "order": 2},
    {"name": "Afdeling Veiligheid & Handhaving", "description": "Veiligheid uitvoering", "order": 3},
    {"name": "Afdeling Bedrijfsvoering", "description": "Ondersteunende diensten", "order": 4},
    {"name": "Afdeling Publiekszaken", "description": "Dienstverlening & Burgerzaken", "order": 5},
    {"name": "Beleid & Strategie", "description": "Beleidsadvisering", "order": 6},
]

SEED_TEAMS = {
    "Afdeling Sociaal": [
        {"name": "Team Jeugd", "order": 1},
        {"name": "Team Wmo", "order": 2},
        {"name": "Team Schuldhulp", "order": 3},
        {"name": "Team Participatie", "order": 4},
    ],
    "Afdeling Ruimte": [
        {"name": "Team Vergunningen", "order": 1},
        {"name": "Team Stedenbouw", "order": 2},
        {"name": "Team Beheer", "order": 3},
    ],
    "Beleid & Strategie": [
        {"name": "Team Sociaal Beleid", "order": 1},
        {"name": "Team Ruimtelijk Beleid", "order": 2},
        {"name": "Team P&C", "order": 3},
    ],
}

SEED_PROGRAMS = [
    {"name": "Programma Sociaal Domein", "code": "P01", "description": "Integrale aanpak sociaal domein", "order": 1},
    {"name": "Programma Jeugd", "code": "P02", "description": "Transformatie jeugdhulp", "order": 2},
    {"name": "Programma Schulden", "code": "P03", "description": "Aanpak armoede en schulden", "order": 3},
    {"name": "Programma Wonen", "code": "P04", "description": "Woningbouw en huisvesting", "order": 4},
    {"name": "Programma Duurzaamheid", "code": "P05", "description": "Energietransitie en klimaat", "order": 5},
    {"name": "Programma Veiligheid", "code": "P06", "description": "Integrale veiligheid", "order": 6},
]

SEED_SUBPROGRAMS = {
    "Programma Sociaal Domein": [
        {"name": "Deelprogramma Preventie", "code": "P01.1", "order": 1},
        {"name": "Deelprogramma Toegang", "code": "P01.2", "order": 2},
        {"name": "Deelprogramma Uitvoering", "code": "P01.3", "order": 3},
    ],
    "Programma Jeugd": [
        {"name": "Deelprogramma Vroegsignalering", "code": "P02.1", "order": 1},
        {"name": "Deelprogramma Specialistische Jeugdhulp", "code": "P02.2", "order": 2},
    ],
    "Programma Schulden": [
        {"name": "Deelprogramma Vroegsignalering Schulden", "code": "P03.1", "order": 1},
        {"name": "Deelprogramma Schuldhulpverlening", "code": "P03.2", "order": 2},
        {"name": "Deelprogramma Nazorg", "code": "P03.3", "order": 3},
    ],
}

# P&C Alignment status
PC_ALIGNMENT_INCOMPLETE = "incomplete"
PC_ALIGNMENT_COMPLETE = "complete"
