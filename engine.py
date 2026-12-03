"""Deterministische Gesprächssteuerung, unabhängig von Streamlit/CrewAI testbar."""
from dataclasses import dataclass, field
from copy import deepcopy
from models import Scenario
from cases import GUIDELINE, PHASES

MAX_MESSAGES = 100

@dataclass
class Session:
    """Hält den vollständigen Zustand eines Gesprächs unabhängig von Streamlit und CrewAI."""

    scenario: Scenario
    messages: list[dict] = field(default_factory=list)
    lookups: list[dict] = field(default_factory=list)
    released: set[str] = field(default_factory=set)
    level: int = 1
    escalation_history: list[int] = field(default_factory=list)
    process: list[str] = field(default_factory=lambda: ['offen']*6)
    process_history: list[dict] = field(default_factory=list)
    status: str = 'active'
    end_reason: str = ''
    feedback: object = None
    feedback_attempted: bool = False
    critical_failure: bool = False

    @classmethod
    def start(cls, scenario):
        """Startet eine neue Sitzung und setzt den Kundenmitteilung-Einstieg."""
        s = cls(scenario=scenario.model_copy(deep=True), level=scenario.initial_level)
        s.messages.append({'role':'assistant','content':scenario.opening})
        s.escalation_history.append(s.level)
        return s

    def finish(self, status, reason):
        """Beendet die Sitzung mit Status und für Feedback nutzbarem Abschlussgrund."""
        self.status, self.end_reason = status, reason

    @staticmethod
    def _farewell(text):
        """Erkennt häufige Verabschiedungen deterministisch ohne zusätzlichen KI-Aufruf."""
        normalized = text.casefold()
        return any(marker in normalized for marker in (
            'tschüss',
            'auf wiedersehen',
            'bis bald',
            'wir sprechen uns',
        ))

    def turn(self, text, backend):
        """Führt eine Mitarbeiter-Nachricht transaktional aus."""
        if self.status != 'active':
            raise ValueError('Gespräch ist beendet.')
        text = text.strip()
        if not text or len(text) > 4000:
            raise ValueError('Bitte 1–4000 Zeichen eingeben.')
        # Transaktion: Fehler im KI-Aufruf verändern den bisherigen Zustand nicht.
        s = deepcopy(self)
        s._turn(text, backend)
        self.__dict__.update(s.__dict__)

    def _turn(self, text, backend):
        """Verarbeitet eine Nachricht, aktualisiert Zustand und ruft nur benötigte KI-Crews auf."""
        sc = self.scenario
        self.messages.append({'role':'user','content':text})
        if len(self.messages) >= MAX_MESSAGES:
            self.finish('failed', 'Nachrichtenlimit (100) erreicht')
            return
        facts = {f.id:f for f in sc.hidden_facts}
        # Analyse und Faktenprüfung erhalten keine vollständige interne Fallakte als Kundentext.
        analysis, requests = backend.analyze({
            'chat_history':self.messages, 'employee_message':text,
            'process_status':self.process, 'escalation_level':self.level,
            'guideline':GUIDELINE, 'success_criteria':sc.success_criteria,
            'message_count':len(self.messages), 'public_facts':sc.public_facts,
            'escalation_triggers':sc.escalation_triggers,'deescalation_triggers':sc.deescalation_triggers,
            'fact_metadata':[{'id':f.id,'release_rule':f.release_rule,'access':f.access} for f in facts.values()],
            'released_fact_ids':sorted(self.released), 'staff_lookups':self.lookups,
            'bad_outcome':sc.bad_outcome, 'approved_references':sc.approved_references,
        })
        self.level = min(5, max(1, self.level + analysis.escalation_delta))
        self.escalation_history.append(self.level)
        self.process = analysis.process
        self.process_history.append({'message_number':len(self.messages),'process':self.process.copy(),'reason':analysis.reason})
        if self.level == 5:
            self.messages.append({'role':'assistant','content':'Ich möchte dieses Gespräch jetzt beenden.'})
            self.finish('failed','Eskalationsstufe 5 – Gesprächsabbruch')
            return

        goal = analysis.target_reached and set(range(1, len(sc.success_criteria)+1)) <= set(analysis.met_criteria) and not self.critical_failure
        if analysis.conversation_end != 'continue':
            if analysis.conversation_end == 'success' and goal:
                self.finish('success','Szenariospezifische Trainingsziele erreicht – Gespräch abgeschlossen')
            else:
                self.finish('failed','Gespräch beendet – kein weiterer Lösungsfortschritt')
            return
        if self._farewell(text):
            self.finish(
                'success' if goal else 'failed',
                'Gespräch durch Verabschiedung beendet'
            )
            return
        for req in requests.requests:
            f = facts.get(req.fact_id)
            # Nur bekannte, freigegebene Kunden- oder Aktenfakten werden verarbeitet.
            if not f or not req.approved or f.id in self.released or f.access == 'evaluation_only':
                continue
            if not req.evidence.strip() or req.evidence.casefold() not in text.casefold():
                continue
            self.released.add(f.id)
            if f.access == 'staff_lookup':
                self.lookups.append({'after_message':len(self.messages),'id':f.id,'value':f.value})
        self.critical_failure = self.critical_failure or analysis.critical_failure
        goal = analysis.target_reached and set(range(1, len(sc.success_criteria)+1)) <= set(analysis.met_criteria) and not self.critical_failure
        # Keine interne Fallakte, keine internen Prüfergebnisse, keine Bewertungsgründe an Kundenagent.
        answer = backend.reply({'persona':sc.persona.model_dump(),'tone':sc.tone,'public_facts':sc.public_facts,'contract_context':sc.contract_context,'customer_reactions':sc.customer_reactions,'expert_question':sc.expert_question,'chat_history':self.messages,'employee_message':text,'approved_facts':{i:facts[i].value for i in self.released if facts[i].access=='customer'},'escalation_level':self.level,'conversation_status':'success' if goal else 'active'})
        self.messages.append({'role':'assistant','content':answer.message})
        if len(self.messages) >= MAX_MESSAGES:
            self.finish('failed','Nachrichtenlimit (100) erreicht')
        elif self._farewell(answer.message):
            self.finish(
                'success' if goal else 'failed',
                'Kunde hat das Gespräch abgeschlossen'
            )
        elif goal:
            if self._farewell(text):
                self.finish('success','Szenariospezifische Trainingsziele erreicht – Gespräch abgeschlossen')
            else:
                self.finish('success','Szenariospezifische Trainingsziele erreicht')
        elif answer.follow_up and answer.follow_up.strip():
            self.messages.append({'role':'assistant','content':answer.follow_up})
            if len(self.messages) >= MAX_MESSAGES:
                self.finish('failed','Nachrichtenlimit (100) erreicht')

    def evaluate(self, backend):
        """Erstellt Feedback erst nach einem abgeschlossenen Gespräch."""
        if self.status == 'active':
            raise ValueError('Feedback erst nach Gesprächsende.')
        self.feedback = backend.evaluate({'chat_history':self.messages,'case_file':self.scenario.model_dump(),'staff_lookups':self.lookups,'conversation_end_reason':self.end_reason,'status':self.status,'process_history':self.process_history,'escalation_history':self.escalation_history,'approved_references':self.scenario.approved_references})
