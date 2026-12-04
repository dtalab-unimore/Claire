context = """Stai progettando una lezione in cui un chatbot (il tutor) parla con uno studente.
La lezione è divisa in fasi. In ogni fase lo studente vede un testo e il tutor presenta la fase. Poi, a ogni risposta dello studente, la risposta viene valutata con un livello, e in base al livello il tutor risponde con un'interazione.

OBIETTIVO DELLA LEZIONE:
{goal}

FRAMEWORK PEDAGOGICO (seguilo fedelmente):
{framework}
"""

phases_prompt = context + """
MATERIALE, diviso in frasi numerate:
{material}

Progetta le fasi della lezione. Rispondi SOLO con un JSON di questo tipo:
{{"phases": [{{"Nome": "...", "Obiettivo": "...", "Descrizione": "...", "Testo": [1, 4], "Numero interazioni massimo": 2}}]}}

- "Descrizione": tutte le istruzioni per il tutor in questa fase: come presentarla, cosa deve fare, cosa non deve fare, che linguaggio usare. Il tutor non vede il framework.
- "Testo": prima e ultima frase del materiale mostrate allo studente. Fasi diverse possono mostrare le stesse frasi.
- "Numero interazioni massimo": quante risposte dello studente al massimo, almeno 1."""

details_prompt = context + """
TUTTE LE FASI: {names}

FASE DA COMPLETARE:
{phase}

Scrivi criterio, interazioni e logica di questa fase. Rispondi SOLO con un JSON di questo tipo:
{{"criteria": [{{"Nome": "...", {levels}}}],
 "interaction": [{{"Nome": "...", "Descrizione": "..."}}],
 "logic": [{{"Criterio": "L1", "Interazione Precedente": "...", "Interazione": "..."}}]}}

- "criteria": un solo criterio, con i livelli dal più basso al più alto.
- "interaction": i modi in cui il tutor può rispondere, con nomi diversi. La descrizione contiene tutte le istruzioni per il tutor.
- "logic": una riga per ogni coppia di livello e interazione precedente. "Interazione" è l'interazione successiva, oppure "next" per passare alla fase seguente.
- Nella prima risposta della fase si usa l'"Interazione Precedente" della prima riga con il livello dello studente.
- Ogni interazione deve essere raggiungibile entro {max_interactions} risposte dello studente."""