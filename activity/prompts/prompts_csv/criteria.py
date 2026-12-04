criteria_prompt = """Dobbiamo valutare la precedente interazione dello studente.
Al momento, ci troviamo nella fase {phase_number}.
La valutazione si basa sul criterio "{criteria_name}". Il criterio viene analizzato in base ai seguenti indicatori di valutazione:

{l_descriptions}

Inoltre, esiste il criterio "non inerente", che si applica quando la risposta dello studente non è per nulla collegata alla domanda posta.
Quando lo studente parla di altre cose, o non risponde affatto alla domanda, allora devi assolutamente selezionare "non inerente". Usa gli altri indicatori di valutazione solo se la risposta dello studente è collegata alla domanda.
Per rispondere, devi sempre procedere nella seguente maniera: (i) prima ragiona step-by-step; (ii) infine, scrivi "Risposta finale: " seguito esclusivamente dal nome dell'indicatore di valutazione ("L1", "L2", ..., "Ln", "non inerente").
Non scrivere nient'altro dopo "Risposta finale: ".
"""