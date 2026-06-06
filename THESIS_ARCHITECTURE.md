# Arhitectura Si Implementarea Proiectului

Prezentul document descrie, într-o formă academică, arhitectura și logica de funcționare a proiectului în stadiul său actual de validare locală pe PC, cu integrarea finală planificată pe platforma robotică NAO.

## Scopul Sistemului

Sistemul urmărește dezvoltarea unui agent conversațional inteligent destinat asistenței educaționale interactive. Din punct de vedere funcțional, aplicația este proiectată pentru a susține un dialog vocal între utilizator și sistem, prin combinarea modulelor de recunoaștere a vorbirii, selecție a răspunsului și sinteză vocală.

În forma actuală, soluția este validată local pe PC, cu scopul de a demonstra funcționarea completă a fluxului conversațional: captură vocală, transcriere, identificarea sursei optime de răspuns, generare textuală atunci când este necesar și redare audio. Această etapă reprezintă fundamentul tehnic necesar pentru integrarea ulterioară pe robotul NAO, care constituie etapa finală de validare a proiectului.

## Arhitectura Generală

Arhitectura aplicației este modulară și este structurată în jurul următoarelor componente principale:

1. componenta de recunoaștere vocală
2. componenta de selecție a răspunsului
3. componenta generativă de fallback
4. componenta de sinteză și livrare audio

Această organizare modulară permite izolarea responsabilităților, testarea independentă a fiecărui modul și extinderea controlată a sistemului către etapa de integrare robotică.

## Fluxul De Prelucrare A Datelor

Fluxul actual de execuție poate fi descris prin următoarea succesiune de pași:

1. utilizatorul formulează oral o întrebare
2. semnalul audio este capturat prin microfonul local
3. întrebarea este transcrisă în text prin serviciul Azure Speech-to-Text
4. textul obținut este normalizat și comparat cu întrebările din baza locală de cunoștințe
5. dacă este identificată o potrivire suficient de bună, răspunsul este preluat din baza locală
6. dacă nu este identificată o potrivire relevantă, întrebarea este transmisă către serviciul Azure OpenAI
7. răspunsul final este convertit în voce prin Azure Text-to-Speech
8. fișierul audio generat este redat local pe PC

Prin această abordare, sistemul combină avantajele unei baze de cunoștințe controlate cu flexibilitatea unei componente generative, utilizată exclusiv în situațiile în care baza locală nu furnizează un răspuns adecvat.

## Descrierea Modulelor

### Modulul principal

Fișierul [main.py](/Users/ancasmacbook/University/Master/Disertatie/main.py#L1) coordonează execuția aplicației. Acesta verifică existența parametrilor de configurare, încarcă baza locală de cunoștințe, pornește bucla conversațională și orchestrează apelurile către modulele STT, baza de cunoștințe, componenta generativă și TTS.

### Modulul de configurare

Fișierul [config.py](/Users/ancasmacbook/University/Master/Disertatie/config.py#L1) centralizează parametrii necesari rulării aplicației. În forma actuală, acesta permite menținerea unor valori convenabile pentru testarea locală și, simultan, suportă suprascrierea acestora prin variabile de mediu.

### Modulul de recunoaștere vocală

Fișierul [audio/azure_stt.py](/Users/ancasmacbook/University/Master/Disertatie/audio/azure_stt.py#L1) implementează recunoașterea vocală prin Azure Speech Services. În stadiul curent, modulul este utilizat pentru captură de la microfonul local, ceea ce permite validarea independentă a performanței STT înainte de integrarea pe robot.

### Modulul de bază de cunoștințe

Fișierul [json_db.py](/Users/ancasmacbook/University/Master/Disertatie/json_db.py#L1) implementează logica de acces la baza de întrebări și răspunsuri. Acest modul normalizează întrebările și aplică o strategie de căutare în mai multe etape:

1. potrivire exactă
2. potrivire pe cuvinte-cheie
3. potrivire aproximativă bazată pe scor de similitudine

Această abordare permite obținerea unor răspunsuri rapide, reproductibile și controlabile pentru întrebările deja acoperite de curriculum.

### Modulul generativ

Fișierul [nlp/gen_api.py](/Users/ancasmacbook/University/Master/Disertatie/nlp/gen_api.py#L1) reprezintă componenta generativă a sistemului. Acesta este utilizat exclusiv în situațiile în care baza locală nu poate furniza un răspuns adecvat, reducând astfel dependența de modelul generativ și păstrând prioritatea asupra conținutului controlat.

### Modulul de sinteză vocală

Fișierul [audio/azure_tts.py](/Users/ancasmacbook/University/Master/Disertatie/audio/azure_tts.py#L1) realizează sinteza răspunsului textual în format audio. În etapa curentă, ieșirea este redată local pe PC, pentru a valida calitatea răspunsului vocal și funcționarea completă a lanțului conversațional.

### Modulele pentru integrarea NAO

Fișierele [nao/file_transfer.py](/Users/ancasmacbook/University/Master/Disertatie/nao/file_transfer.py#L1) și [nao/audio_player.py](/Users/ancasmacbook/University/Master/Disertatie/nao/audio_player.py#L1) constituie baza tehnică pentru etapa finală de integrare cu robotul NAO. În forma actuală, aceste module sunt păstrate separat de fluxul principal, pentru a nu afecta procesul de validare locală.

## Logica De Selecție A Răspunsului

Un element central al proiectului îl reprezintă strategia de selecție a sursei răspunsului. Sistemul nu apelează direct la un model generativ pentru orice întrebare, ci prioritizează baza locală de cunoștințe. Această decizie este justificată de două obiective principale:

- creșterea controlului asupra corectitudinii informației furnizate
- reducerea numărului de apeluri externe și, implicit, a costului și latenței asociate

Componenta generativă este utilizată doar ca mecanism de fallback, ceea ce permite combinarea unei baze de cunoștințe curate cu flexibilitatea unui serviciu inteligent capabil să răspundă la întrebări neacoperite explicit.

## Contributia Originala

Contribuția originală a proiectului poate fi sintetizată prin următoarele direcții:

1. definirea fluxului de prelucrare a datelor și a interacțiunii dintre modulele de recunoaștere vocală, bază de cunoștințe, componentă generativă și sinteză vocală
2. implementarea unui lanț conversațional complet, validat local pe PC, capabil să transforme intrarea vocală în răspuns audio
3. realizarea bazei de date educaționale și a logicii de selecție a sursei răspunsului, prin prioritizarea cunoștințelor locale și utilizarea fallback-ului generativ
4. pregătirea bazei tehnice pentru integrarea pe robotul NAO, prin existența modulelor dedicate transferului și redării audio
5. configurarea unui comportament generativ orientat către context educațional universitar, prin definirea promptului de sistem și limitarea utilizării componentei generative la situațiile relevante

Această contribuție nu constă exclusiv în utilizarea unor servicii externe existente, ci în modul în care acestea sunt orchestrate într-o arhitectură coerentă, orientată către interacțiune educațională și extindere robotică.

## Justificarea Etapei De Validare Locală

Validarea locală pe PC reprezintă o etapă tehnică justificată și necesară. Înaintea integrării pe robot, este esențial să fie demonstrate independent următoarele aspecte:

- funcționarea corectă a recunoașterii vocale
- funcționarea corectă a sintezei vocale
- corectitudinea logicii de selecție a răspunsului
- coerența fluxului complet de la întrebare la răspuns audio

Această etapă reduce complexitatea procesului de depanare, întrucât separă problemele specifice aplicației software de problemele specifice platformei robotice.

## Direcția De Integrare Pe NAO

Etapa finală a proiectului constă în înlocuirea ieșirii audio locale cu o ieșire audio redată prin robotul NAO. În această strategie, arhitectura generală a aplicației rămâne neschimbată, iar integrarea robotică afectează în principal etapa de livrare a răspunsului audio.

Prin urmare, soluția actuală poate fi privită ca un nucleu conversațional validat local, peste care va fi adăugat stratul de execuție fizică specific platformei robotice.

## Concluzie

În stadiul actual, proiectul demonstrează funcționalitatea esențială a unui agent conversațional educațional bazat pe interacțiune vocală, selecție inteligentă a sursei răspunsului și sinteză audio. Organizarea modulară a soluției permite atât validarea locală riguroasă, cât și extinderea ulterioară către integrarea pe robotul NAO, fără a necesita o reproiectare completă a aplicației.