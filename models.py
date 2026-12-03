"""Gemeinsame Datenmodelle für alle Crews und die Python-Steuerung."""

from typing import Literal
from pydantic import BaseModel, Field, model_validator

# Diese Literals begrenzen Kategorien, Schwierigkeit und Prozessstatus auf erlaubte Werte.
Category = Literal['Trauer & Existenz', 'Konflikt & Deeskalation', 'Beratung & Geduld', 'Risiko & Compliance']
Difficulty = Literal['Anfänger', 'Fortgeschritten', 'Experte']
Phase = Literal['offen', 'in Bearbeitung', 'erfüllt', 'nicht anwendbar']

class Fact(BaseModel):
    """Einzige freigabefähige Information mit öffentlicher oder interner Zugriffsklasse."""
    id: str = Field(pattern=r'^[a-z][a-z0-9_]*$')
    value: str = Field(min_length=1)
    release_rule: str = Field(min_length=1)
    access: Literal['customer', 'staff_lookup', 'evaluation_only'] = 'customer'

class Persona(BaseModel):
    """Fiktive Kundeneigenschaften, die der Kunden-Agent erhält."""
    name: str
    age: int = Field(ge=18, le=110)
    personality: str
    motivation: str
    expectations: str
    emotion: str
    expression: str

class Scenario(BaseModel):
    """Vollständige Beschreibung eines festen oder KI-generierten Trainingsfalls."""
    title: str
    category: Category
    difficulty: Difficulty
    persona: Persona
    problem: str
    focus: str
    tone: str
    contract_context: str
    public_facts: list[str] = Field(min_length=1)
    hidden_facts: list[Fact] = Field(min_length=1)
    opening: str = Field(min_length=1)
    initial_level: int = Field(ge=1, le=4)
    expert_question: str
    escalation_triggers: list[str] = Field(min_length=1)
    deescalation_triggers: list[str] = Field(min_length=1)
    customer_reactions: str
    good_outcome: str
    bad_outcome: str
    challenges: list[str]
    success_criteria: list[str] = Field(min_length=1)
    abort_criteria: list[str]
    approved_references: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def unique_facts(self):
        ids = [f.id for f in self.hidden_facts]
        if len(set(ids)) != len(ids):
            raise ValueError('Fakten-IDs müssen eindeutig sein.')
        return self

class Analysis(BaseModel):
    """Strukturierte interne Analyse einer einzelnen Mitarbeiter-Nachricht."""
    escalation_delta: Literal[-1, 0, 1]
    process: list[Phase] = Field(min_length=6, max_length=6)
    met_criteria: list[int]  # 1-basierte IDs
    critical_failure: bool = False
    target_reached: bool
    reason: str
    conversation_end: Literal['continue', 'success', 'failed'] = 'continue'

class FactRequest(BaseModel):
    fact_id: str
    approved: bool
    evidence: str  # wörtlicher Ausschnitt aus letzter Mitarbeiternachricht
    reason: str

class FactReview(BaseModel):
    requests: list[FactRequest]

class CustomerReply(BaseModel):
    message: str = Field(min_length=1)
    follow_up: str | None = None

class KPIs(BaseModel):
    """Fünf bewertbare Gesprächskompetenzen und optionaler Gesamtscore."""
    empathy: int | None = Field(ge=0, le=100)
    communication: int | None = Field(ge=0, le=100)
    problem_solving: int | None = Field(ge=0, le=100)
    listening: int | None = Field(ge=0, le=100)
    conflict_resolution: int | None = Field(ge=0, le=100)

    @property
    def overall(self):
        """Berechnet den Gesamtscore nur, wenn alle fünf KPI-Werte vorhanden sind."""
        values = list(self.model_dump().values())
        return round(sum(values) / 5, 1) if all(v is not None for v in values) else None

class Feedback(BaseModel):
    """Vom Feedback-Agent erzeugte und für die UI freigegebene Auswertung."""
    strengths: list[str] = Field(min_length=3, max_length=3)
    improvements: list[str] = Field(min_length=3, max_length=3)
    kpis: KPIs
    goal_status: str
    detailed_analysis: str
    evidence: list[str]
    alternative_phrases: list[str]
    next_training: str

class QualityReview(BaseModel):
    """Qualitätsprüfung des Feedbackentwurfs mit Freigabe oder Korrekturhinweisen."""
    approved: bool
    corrections: list[str]
    unverifiable: list[str]
