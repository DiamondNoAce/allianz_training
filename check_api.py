"""Kleiner echter CrewAI-/Blablador-Verbindungstest (benötigt API-Key)."""

from agents import CrewBackend
from cases import FIXED_CASES

if __name__ == '__main__':
    # Der erste feste Fall liefert einen kleinen realen Kunden-Antwortentest.
    sc = FIXED_CASES['1']
    reply = CrewBackend().reply({'persona':sc.persona.model_dump(),'tone':sc.tone,'public_facts':sc.public_facts,'contract_context':sc.contract_context,'customer_reactions':sc.customer_reactions,'expert_question':sc.expert_question,'chat_history':[{'role':'assistant','content':sc.opening},{'role':'user','content':'Guten Tag, mein herzliches Beileid. Wie kann ich Ihnen helfen?'}],'employee_message':'Guten Tag, mein herzliches Beileid. Wie kann ich Ihnen helfen?','approved_facts':{},'escalation_level':2,'conversation_status':'active'})
    print('CrewAI / Blablador erfolgreich verbunden:')
    print(reply.message)
