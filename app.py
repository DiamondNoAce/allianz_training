"""Streamlit-Frontend. Start: python -m streamlit run app.py"""

import streamlit as st

from cases import FIXED_CASES, CATEGORIES, TOPICS, PHASES
from engine import Session
from agents import CrewBackend

st.set_page_config(page_title='Service Training | Hochschulprototyp', page_icon='💬', layout='wide')
st.title('Service Training Studio')
st.caption('ISE · Hochschulprototyp für den Allianz-Kundenservice · Fiktive Trainingsfälle')
st.info('Geschützter Lernraum. Bitte keine echten Kundendaten, Namen, Vertragsnummern oder vertraulichen Unternehmensinformationen eingeben. Keine betriebliche Leistungsüberwachung.')

# Streamlit behält die aktive Trainingssitzung während Reruns über diese Session State Variable.
if 'training' not in st.session_state:
    st.session_state.training = None

with st.sidebar:
    st.header('Training konfigurieren')

    # Die Auswahl bestimmt, ob ein festes Trainingsszenario oder ein KI-generiertes Szenario gestartet wird.
    category = st.selectbox('Kategorie', CATEGORIES)
    source = st.radio('Falltyp', ['Pflichtszenario', 'Neues KI-Szenario'])
    fixed_ids = [i for i, sc in FIXED_CASES.items() if sc.category == category]

    if source == 'Pflichtszenario':
        selected = st.selectbox('Trainingsfall', fixed_ids, format_func=lambda i: FIXED_CASES[i].title)
        st.caption('Fester Schwierigkeitsgrad: ' + FIXED_CASES[selected].difficulty)
    else:
        topic = st.selectbox('Thema', TOPICS[category])
        difficulty_label = st.selectbox(
            'Schwierigkeitsgrad',
            ['Anfänger', 'Fortgeschritten', 'Experte'],
            index=1,
        )
        difficulty = difficulty_label

    if st.session_state.training:
        st.caption('Neue Auswahl gilt erst beim Start eines neuen Trainings. Der aktuelle Chat wird dann verworfen.')

    if st.button('Training starten', type='primary', use_container_width=True):
        try:
            if source == 'Pflichtszenario':
                scenario = FIXED_CASES[selected]
            else:
                # Neue Fälle werden durch den Scenario Designer erzeugt und vor der Nutzung validiert.
                with st.spinner('Scenario Designer entwickelt den Fall …'):
                    scenario = CrewBackend().design(category, topic, difficulty, [s.model_dump() for s in FIXED_CASES.values()])
            st.session_state.training = Session.start(scenario)
            st.rerun()
        except Exception as exc:
            st.error(f'Start nicht möglich ({type(exc).__name__}). Prüfe .env, Modell, API-Verbindung oder versuche es erneut.')

    if st.session_state.training:
        if st.button('Denselben Fall erneut trainieren', use_container_width=True):
            current = st.session_state.training
            st.session_state.training = Session.start(current.scenario)
            st.rerun()
        if st.button('Training löschen', use_container_width=True):
            st.session_state.training = None
            st.rerun()

session = st.session_state.training
if session is None:
    st.subheader('Bereit für dein nächstes Kundengespräch?')
    st.write('Wähle links eine Kategorie und einen Pflichtfall oder lasse einen neuen Fall generieren. Trainiere anschließend in deiner Rolle als Kundenservice-Mitarbeiter:in.')
    cols = st.columns(2)
    for i, sc in enumerate(FIXED_CASES.values()):
        with cols[i%2]:
            with st.container(border=True):
                st.subheader(sc.category)
                st.write(sc.title)
                st.caption(sc.focus)
    st.stop()

sc = session.scenario
st.subheader(sc.title if sc.category != 'Risiko & Compliance' else 'Klärung eines Versicherungsanliegens')
st.caption(f'{sc.category} · {sc.difficulty}')
chat, side = st.columns([3, 1])
with side:
    st.markdown('**Deine Rolle**')
    st.write('Allianz-Kundenservice')
    st.markdown('**Nachrichten**')
    st.progress(len(session.messages)/100, text=f'{len(session.messages)} von 100')
    with st.expander('Gesprächsleitfaden'):
        for phase in PHASES:
            st.write(phase)
    if session.status == 'active' and st.button('Training vorzeitig beenden'):
        session.finish('manual', 'Manuell beendet')
        st.rerun()
    st.markdown('**Simulierte Aktenauskunft**')
    st.caption('Für eine interne Prüfung formuliere im Chat, welchen Punkt du in der Akte prüfst. Die verfügbaren Ergebnisse erscheinen hier; sie werden nicht automatisch dem Kunden mitgeteilt.')
    if not session.lookups:
        st.caption('Noch keine Aktenauskunft angefragt.')
    for lookup in session.lookups:
        st.write(lookup['value'])
with chat:
    st.markdown('**Gespräch**')
    for msg in session.messages:
        with st.chat_message(msg['role'], avatar='👤' if msg['role']=='assistant' else '🎧'):
            st.caption('Kunde/Kundin' if msg['role']=='assistant' else 'Du · Kundenservice')
            st.markdown(msg['content'])
    if session.status == 'active':
        prompt = st.chat_input('Deine Antwort an den Kunden …', max_chars=4000)
        if prompt:
            try:
                with st.spinner('Kunde reagiert …'):
                    session.turn(prompt, CrewBackend())
                st.rerun()
            except Exception as exc:
                st.error(f'Antwort konnte nicht verarbeitet werden ({type(exc).__name__}). Der Chat ist unverändert. Prüfe die API-Verbindung und sende die Antwort erneut.')
    else:
        if session.status == 'success':
            st.success('Training abgeschlossen – Trainingsziele erreicht.')
        else:
            st.warning('Training beendet – ' + session.end_reason)
        if session.feedback is None:
            retry = st.button('Trainingsfeedback erneut erstellen', type='primary') if session.feedback_attempted else False
            if not session.feedback_attempted or retry:
                session.feedback_attempted = True
                try:
                    with st.spinner('Feedback wird erstellt und geprüft …'):
                        session.evaluate(CrewBackend())
                    st.rerun()
                except Exception as exc:
                    st.error(f'Feedback konnte nicht erstellt werden ({type(exc).__name__}). Bitte erneut versuchen.')

if session.feedback is not None:
    fb = session.feedback
    st.divider()
    st.header('Dein Trainingsfeedback')
    st.caption('KI-gestützte Lernhilfe; keine verbindliche fachliche Bewertung oder Leistungsüberwachung.')
    overall = fb.kpis.overall
    st.metric('Gesamt-Score', f'{overall:g}/100' if overall is not None else 'Nicht beurteilbar')
    labels = {'empathy':'Empathie','communication':'Kommunikationsstärke','problem_solving':'Problemlösung','listening':'Aktives Zuhören','conflict_resolution':'Konfliktlösung'}
    for key, value in fb.kpis.model_dump().items():
        if value is None:
            st.write(f'{labels[key]}: nicht beurteilbar')
        else:
            st.progress(value/100, text=f'{labels[key]}: {value}/100')
    a,b = st.columns(2)
    with a:
        st.subheader('Das hast du gut gemacht')
        for item in fb.strengths: st.write('• ' + item)
    with b:
        st.subheader('Das kannst du verbessern')
        for item in fb.improvements: st.write('• ' + item)
    with st.expander('Ausführliche Analyse', expanded=True):
        st.write(fb.goal_status)
        st.write(fb.detailed_analysis)
        st.markdown('**Konkrete Gesprächsbelege**')
        for item in fb.evidence: st.write('• ' + item)
        st.markdown('**Alternative Formulierungen**')
        for item in fb.alternative_phrases: st.write('• ' + item)
        st.markdown('**Nächster Lernschritt**')
        st.write(fb.next_training)
    with st.expander('Gesprächsverlauf und Prozessphasen'):
        st.line_chart(session.escalation_history)
        for label, status in zip(PHASES, session.process):
            st.write(f'{label}: {status}')
