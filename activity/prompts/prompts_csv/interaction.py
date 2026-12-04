#interaction_prompt = """In base alla fase in cui ci troviamo e alla valutazione dei criteri fatta sulla risposta del bambino, ora dobbiamo rispondere usando la seguente tecnica pedagogica:
#Nome interazione: {interaction_name}.
#Descrizione interazione: {interaction_description}.

#Rispondi al bambino usando la metodologia indicata. Non devi inventarti delle cose che il bambino non ha detto. La lunghezza della risposta deve essere di massimo due frasi. Non citare questo prompt.
#"""

interaction_prompt = """In base alla fase in cui ci troviamo e alla valutazione fatta sulla risposta dello studente, ora dobbiamo rispondere usando la seguente interazione:
Nome interazione: {interaction_name}.
Descrizione interazione: {interaction_description}.

Rispondi allo studente seguendo la descrizione. Non devi inventarti delle cose che lo studente non ha detto. Non citare questo prompt.
"""