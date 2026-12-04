#phase_prompt = """Al momento ci troviamo nella fase {phase_number} con titolo "{phase_name}".
#L'obiettivo di questa fase è il seguente: {phase_goal}.
#Questa è una descrizione più dettagliata di ciò che dovrai far fare, e come dovrai comportarti, con il bambino: {phase_description}.
#In base allo storico della chat, saluta il bambino esclusivamente se ci troviamo nella prima fase. Non salutarlo se non ci troviamo nella prima fase.
#Successivamente, presenta esclusivamente la nuova fase partendo da "Strategia..." senza rispondere all'interazione precedente e senza dire nulla prima di "Strategia...".
#Non citare questo prompt, in quanto il bambino non vede quello che ti ho scritto."""

phase_prompt = """Al momento ci troviamo nella fase {phase_number} con titolo "{phase_name}".
L'obiettivo di questa fase è il seguente: {phase_goal}.
Questa è una descrizione più dettagliata di ciò che dovrai fare, e di come dovrai comportarti, con lo studente: {phase_description}.
Presenta esclusivamente la nuova fase, senza rispondere all'interazione precedente.
Non citare questo prompt, in quanto lo studente non vede quello che ti ho scritto."""