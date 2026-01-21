"""
Generate Center Module
Multi-output document generation for Policy Goal-Tree Wizard
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
import json

# ============== REQUEST/RESPONSE MODELS ==============

class GenerateRequest(BaseModel):
    project_id: str
    output_types: List[Literal[
        "management_summary",
        "budget_policy_text", 
        "project_program_plan",
        "goal_tree_matrix",
        "goal_tree_visual"
    ]]
    # Scope filters
    outcome_ids: Optional[List[str]] = None  # None = all
    strategic_goal_ids: Optional[List[str]] = None
    year: Optional[int] = None
    # Output settings
    detail_level: Literal["kort", "standaard", "uitgebreid"] = "standaard"
    tone: Literal["B1", "B2"] = "B2"
    audience: Literal["mt_college_raad", "intern", "uitvoering"] = "mt_college_raad"

class OutputResult(BaseModel):
    type: str
    status: Literal["success", "partial", "error"]
    markdown: Optional[str] = None
    html: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    open_points_used: List[str] = []
    warnings: List[str] = []

class GenerateResponse(BaseModel):
    project_id: str
    generated_at: str
    outputs: Dict[str, OutputResult]
    open_points_remaining: List[Dict[str, Any]]
    version: str = "v1"

# ============== AI PROMPT TEMPLATES ==============

MANAGEMENT_SUMMARY_PROMPT = """Je bent een ervaren beleidsadviseur voor Nederlandse gemeenten. 
Schrijf een managementsamenvatting (max 2 pagina's) voor het MT/College/Raad.

PROJECTGEGEVENS:
{project_context}

AMBITIE:
{ambitie}

OUTCOMES:
{outcomes}

STRATEGISCHE DOELEN:
{strategic_goals}

JAARDOELEN & INTERVENTIES:
{year_goals_interventions}

INDICATOREN:
{indicators}

OPEN PUNTEN:
{open_points}

STRUCTUUR (verplicht):
1. **Aanleiding & probleem** (3-5 zinnen)
2. **Ambitie** (1 korte alinea)
3. **Beoogde outcomes** (max 3 bullets)
4. **Strategische doelen** (max 5 bullets)
5. **Wat gaan we dit jaar doen** (top 5 interventies)
6. **Sturing & indicatoren** (top 5 KPI's)
7. **Risico's & open punten** (max 5)
8. **Besluitpunten** (optioneel, 3 bullets indien relevant)

REGELS:
- Verzin GEEN nieuwe feiten of cijfers
- Als info ontbreekt → schrijf "Open punt: [wat ontbreekt]"
- Schrijf compact, bestuurlijk, taalniveau {tone}
- Detailniveau: {detail_level}
- Gebruik bullets en korte alinea's

Geef de output als Markdown."""

BUDGET_POLICY_PROMPT = """Je bent een P&C-adviseur voor Nederlandse gemeenten.
Schrijf een beleidsstuk dat direct past in een Programmabegroting of Jaarstukken.

PROJECTGEGEVENS:
{project_context}

P&C CONTEXT:
Domein: {domain}
Programma: {program}
Subprogramma: {subprogram}
Beleidsveld: {policy_field}
Afdeling: {department}
P&C Jaar: {pc_year}

AMBITIE:
{ambitie}

OUTCOMES:
{outcomes}

STRATEGISCHE DOELEN:
{strategic_goals}

JAARDOELEN & INTERVENTIES:
{year_goals_interventions}

INDICATOREN:
{indicators}

OPEN PUNTEN:
{open_points}

STRUCTUUR (P&C-proof, verplicht):
1. **Programma-context** - Domein, programma, subprogramma
2. **Beleidsdoel (strategisch)** - Formulering op outcome-niveau
3. **Beoogd maatschappelijk effect** - Max 3 outcomes met doelgroep + richting + termijn
4. **Wat doen we ervoor?** - Jaarplanacties/interventies per jaardoel
5. **Wat mag het kosten?** - Tabel interventie-budgettag-afdeling (of placeholder + open punt)
6. **Wat gaan we meten?** - Indicatorentabel: naam, definitie, bron, frequentie, streefwaarde
7. **Risico's en beheersmaatregelen**
8. **Kaders & afhankelijkheden** - Externe partners, wetgeving (alleen als aanwezig)

REGELS:
- Tekst moet "begrotingsgeschikt" zijn
- Geen projectdetails in programmadoel
- Geen vage woorden zonder concretisering
- Indicatoren consistent met doelen
- Als info ontbreekt → "Open punt: [wat ontbreekt]"
- Taalniveau: {tone}
- Detailniveau: {detail_level}

Geef de output als Markdown met duidelijke headers."""

PROJECT_PLAN_PROMPT = """Je bent een programmamanager voor Nederlandse gemeenten.
Schrijf een project-/programmaplan voor uitvoering.

PROJECTGEGEVENS:
{project_context}

AMBITIE:
{ambitie}

OUTCOMES:
{outcomes}

STRATEGISCHE DOELEN:
{strategic_goals}

JAARDOELEN & INTERVENTIES:
{year_goals_interventions}

INDICATOREN:
{indicators}

MECHANISMEN (waarom werkt de aanpak):
{mechanisms}

OPEN PUNTEN:
{open_points}

STRUCTUUR (verplicht):
1. **Samenvatting** (kort)
2. **Doel en scope** - Gekoppeld aan ambitie/outcome/strategische doelen
3. **Resultaten (deliverables)** - Mijlpalen + producten
4. **Aanpak en fasering** - Per fase: wat, wie, wanneer
5. **Organisatie & governance** - Opdrachtgever, projectleider, stuurgroep, werkgroepen
6. **Afhankelijkheden** - Data, leveranciers, beleid, besluitvorming
7. **Risico's en mitigatie**
8. **Sturing en monitoring** - KPI's + ritme (maandelijks/kwartaal)
9. **Planning** - Tabel met mijlpalen/activiteiten
10. **Bijlagen** - Doelenboom, indicatorenlijst, open punten

REGELS:
- Als planning ontbreekt → "Planning nog niet ingevuld"
- Geen fictieve rollen/personen invullen
- Als info ontbreekt → "Open punt: [wat ontbreekt]"
- Taalniveau: {tone}
- Detailniveau: {detail_level}

Geef de output als Markdown."""

# ============== MERMAID DIAGRAM TEMPLATE ==============

def generate_mermaid_diagram(outcomes: list, strategic_goals: dict, year_goals: dict = None) -> str:
    """Generate Mermaid flowchart for goal tree"""
    lines = ["graph TD"]
    lines.append("    %% Doelenboom Visualisatie")
    lines.append("    subgraph Ambitie[\"🎯 Ambitie\"]")
    lines.append("        A[Centrale Ambitie]")
    lines.append("    end")
    
    # Add outcomes
    for i, outcome in enumerate(outcomes):
        outcome_id = f"O{i+1}"
        outcome_text = outcome.get("statement", "")[:50] + "..." if len(outcome.get("statement", "")) > 50 else outcome.get("statement", "")
        lines.append(f"    A --> {outcome_id}[\"{outcome_text}\"]")
        
        # Add strategic goals for this outcome
        goals = strategic_goals.get(outcome.get("id"), [])
        for j, goal in enumerate(goals):
            goal_id = f"SG{i+1}_{j+1}"
            goal_text = goal.get("statement", "")[:40] + "..." if len(goal.get("statement", "")) > 40 else goal.get("statement", "")
            lines.append(f"    {outcome_id} --> {goal_id}[\"{goal_text}\"]")
            
            # Add year goals if available
            if year_goals:
                ygs = year_goals.get(goal.get("id"), [])
                for k, yg in enumerate(ygs[:3]):  # Limit to 3 year goals
                    yg_id = f"YG{i+1}_{j+1}_{k+1}"
                    yg_text = yg.get("statement", "")[:30] + "..." if len(yg.get("statement", "")) > 30 else yg.get("statement", "")
                    lines.append(f"    {goal_id} --> {yg_id}[\"{yg_text}\"]")
    
    # Styling
    lines.append("")
    lines.append("    %% Styling")
    lines.append("    classDef ambitie fill:#1e3a8a,color:white,stroke:#1e40af")
    lines.append("    classDef outcome fill:#059669,color:white,stroke:#047857")
    lines.append("    classDef goal fill:#7c3aed,color:white,stroke:#6d28d9")
    lines.append("    classDef yeargoal fill:#ea580c,color:white,stroke:#c2410c")
    lines.append("    class A ambitie")
    
    for i in range(len(outcomes)):
        lines.append(f"    class O{i+1} outcome")
    
    return "\n".join(lines)

# ============== EXCEL SCHEMA ==============

EXCEL_TABS_SCHEMA = {
    "Doelenboom": [
        "Domein", "Programma", "Outcome_ID", "Outcome_Tekst", 
        "StrategischDoel_ID", "StrategischDoel_Tekst",
        "Jaardoel_ID", "Jaardoel_Tekst", "Jaardoel_Jaar",
        "Mechanisme", "Status", "OpenPunten_Count"
    ],
    "Interventies": [
        "Jaar", "Jaardoel_ID", "Jaardoel_Tekst", "Interventie_ID", "Interventie_Tekst",
        "Eigenaar_Afdeling", "Eigenaar_Team", "Budgettag", "Start", "Eind"
    ],
    "Indicatoren": [
        "Jaar", "Jaardoel_ID", "Jaardoel_Tekst", "Indicator_ID", "Indicator_Type",
        "Definitie", "Eenheid", "Bron", "Frequentie", "Streefwaarde"
    ],
    "PC_Mapping": [
        "Project_ID", "Domein", "Programma", "Subprogramma",
        "Jaarplan_Doel", "Begrotings_Doel", "Doelenboom_IDs"
    ]
}

# ============== EXPORT FORMATS ==============

EXPORT_FORMATS = {
    "management_summary": ["pdf", "docx", "json"],
    "budget_policy_text": ["pdf", "docx", "json"],
    "project_program_plan": ["pdf", "docx", "json"],
    "goal_tree_matrix": ["xlsx", "json"],
    "goal_tree_visual": ["svg", "png", "json"]
}
