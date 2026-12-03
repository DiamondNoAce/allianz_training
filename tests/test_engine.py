import unittest

from cases import FIXED_CASES, CATEGORIES
from models import Analysis, FactReview, FactRequest, CustomerReply, KPIs, Feedback
from engine import Session
from agents import CrewBackend

class FakeBackend:
    """Offline-Ersatz für CrewAI; steuert vorhersehbare Analyse- und Antwortwerte."""
    def __init__(self, delta=0, requests=(), goal=False, met=(), follow=None, fail=False, conversation_end='continue'):
        self.delta, self.requests, self.goal, self.met, self.follow, self.fail = delta, requests, goal, met, follow, fail
        self.conversation_end = conversation_end
        self.reply_data = None
    def analyze(self, data):
        return Analysis(escalation_delta=self.delta, process=['offen']*6, met_criteria=list(self.met), target_reached=self.goal, reason='Test', conversation_end=self.conversation_end), FactReview(requests=list(self.requests))
    def reply(self, data):
        self.reply_data = data
        if self.fail: raise RuntimeError('Testfehler')
        return CustomerReply(message='Testantwort', follow_up=self.follow)

def req(id, evidence='Vertragsnummer'):
    """Hilfsfunktion für einen freigegebenen Test-Faktenantrag."""
    return FactRequest(fact_id=id, approved=True, evidence=evidence, reason='Test')

class EngineTests(unittest.TestCase):
    def test_evaluate_returns_last_feedback_after_five_rejections(self):
        backend = CrewBackend.__new__(CrewBackend)
        feedback = Feedback(
            strengths=['Empathie', 'Zuhören', 'Klare Sprache'],
            improvements=['Präzision', 'Aktives Nachfragen', 'Konkrete nächste Schritte'],
            kpis=KPIs(
                empathy=70,
                communication=70,
                problem_solving=70,
                listening=70,
                conflict_resolution=70,
            ),
            goal_status='Teilweise erreicht',
            detailed_analysis='Fallback-Entwurf',
            evidence=['Beleg'],
            alternative_phrases=['Alternative'],
            next_training='Nächster Schritt',
        )
        review = type('Review', (), {
            'approved': False,
            'corrections': ['Nachbessern'],
            'unverifiable': [],
            'model_dump': lambda self: {
                'approved': False,
                'corrections': ['Nachbessern'],
                'unverifiable': [],
            },
        })()

        calls = {'count': 0}
        def run(specs, payload, name):
            calls['count'] += 1
            return feedback, review

        backend.run = run
        result = backend.evaluate({'chat_history': [], 'case_file': {}})
        self.assertIs(result, feedback)
        self.assertEqual(calls['count'], 5)
    def test_fixed_cases(self):
        self.assertEqual(len(FIXED_CASES),4)
        self.assertEqual({s.category for s in FIXED_CASES.values()},set(CATEGORIES))
    def test_farewell_ends_conversation(self):
        s=Session.start(FIXED_CASES['1'])
        s.turn('Vielen Dank, auf Wiedersehen.',FakeBackend(goal=True,met=[1,2,3]))
        self.assertNotEqual(s.status,'active')
    def test_customer_farewell_ends_conversation(self):
        s=Session.start(FIXED_CASES['1'])
        b=FakeBackend()
        b.reply=lambda data: CustomerReply(message='Vielen Dank, tschüss.')
        s.turn('Das Anliegen ist geklärt.',b)
        self.assertNotEqual(s.status,'active')
    def test_analysis_can_end_without_escalation_or_limit(self):
        s=Session.start(FIXED_CASES['2'])
        s.turn('Ich kann Ihnen keine Lösung anbieten.',FakeBackend(conversation_end='failed'))
        self.assertEqual(s.status,'failed')
    def test_manual_end_is_available_for_feedback(self):
        s=Session.start(FIXED_CASES['1'])
        s.finish('manual','Manuell beendet')
        self.assertNotEqual(s.status,'active')
    def test_release(self):
        s=Session.start(FIXED_CASES['1'])
        b=FakeBackend(requests=[req('contract_number'),req('monthly_loan_payment','Hausrate'),req('fake')])
        s.turn('Wie lautet Ihre Vertragsnummer?',b)
        self.assertEqual(s.released,{'contract_number'})
        self.assertEqual(set(b.reply_data['approved_facts']),{'contract_number'})
        self.assertNotIn('delay_reason',str(b.reply_data))
    def test_staff_lookup_separate(self):
        s=Session.start(FIXED_CASES['1'])
        b=FakeBackend(requests=[req('delay_reason','prüfe den Status')])
        s.turn('Ich prüfe den Status.',b)
        self.assertEqual(len(s.lookups),1)
        self.assertNotIn(s.lookups[0]['value'],str(b.reply_data))
    def test_evaluation_only(self):
        s=Session.start(FIXED_CASES['4'])
        b=FakeBackend(requests=[req('suspicion','Verdacht')])
        s.turn('Zeige mir den Verdacht.',b)
        self.assertFalse(s.released)
    def test_stage_five(self):
        s=Session.start(FIXED_CASES['2'])
        b=FakeBackend(delta=1)
        s.turn('Test',b)
        self.assertEqual((s.level,s.status),(5,'failed'))
        self.assertIsNone(b.reply_data)
    def test_minimum_level(self):
        s=Session.start(FIXED_CASES['3'])
        s.turn('Test',FakeBackend(delta=-1)); s.turn('Test',FakeBackend(delta=-1))
        self.assertEqual(s.level,1)
    def test_goal_requires_all_criteria(self):
        s=Session.start(FIXED_CASES['1'])
        s.turn('Test',FakeBackend(goal=True,met=[1,2]))
        self.assertEqual(s.status,'active')
        s.turn('Test',FakeBackend(goal=True,met=[1,2,3]))
        self.assertEqual(s.status,'success')
    def test_limit(self):
        s=Session.start(FIXED_CASES['1'])
        s.messages=[{'role':'assistant','content':'test'}]*98
        s.turn('Test',FakeBackend(follow='Zusatz'))
        self.assertEqual((len(s.messages),s.status),(100,'failed'))
    def test_transaction(self):
        s=Session.start(FIXED_CASES['1'])
        with self.assertRaises(RuntimeError): s.turn('Test',FakeBackend(fail=True))
        self.assertEqual(len(s.messages),1)
    def test_score(self):
        k=KPIs(empathy=80,communication=90,problem_solving=70,listening=100,conflict_resolution=60)
        self.assertEqual(k.overall,80)
        k.empathy=None
        self.assertIsNone(k.overall)
    def test_replay(self):
        s=Session.start(FIXED_CASES['1']); s.turn('Test',FakeBackend())
        r=Session.start(s.scenario)
        self.assertEqual(len(r.messages),1)
        self.assertEqual(r.level,3)

if __name__=='__main__': unittest.main()
