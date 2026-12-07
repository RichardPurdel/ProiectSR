Smart Recipe Recommender

Descrierea proiectului

Smart Recipe Recommender este o aplicatie web care are ca scop recomandarea de retete culinare in functie de ingredientele disponibile, preferintele utilizatorilor si interactiunile acestora cu retetele din aplicatie.

Am pornit de la o problema des intalnita in viata de zi cu zi, si anume alegerea unei retete atunci cand avem anumite ingrediente disponibile, dar nu stim ce am putea prepara cu acestea.

Pe langa cautarea dupa ingrediente, am implementat mai multe metode de recomandare, astfel incat utilizatorii sa poata primi sugestii personalizate in functie de preferintele lor, de retetele favorite, de ratingurile acordate si de interactiunile celorlalti utilizatori.

Tehnologii utilizate

Python

Flask

HTML, CSS si JavaScript

SQLite

Pandas

NumPy

Scikit-learn

Flask-Login

Deep Translator

Langdetect

Dataset utilizat

Pentru acest proiect am utilizat un dataset de retete culinare disponibil pe platforma Kaggle.

Dataset-ul initial contine 13.501 retete si urmatoarele coloane principale:

Title - numele retetei;

Ingredients - lista ingredientelor;

Instructions - instructiunile de preparare;

Image_Name - numele imaginii asociate retetei;

Cleaned_Ingredients - lista ingredientelor prelucrate.

Inainte de utilizarea datelor in cadrul algoritmilor, am realizat o etapa de preprocesare care presupune:

Eliminarea inregistrarilor care contin valori lipsa in coloanele necesare;

Redenumirea coloanei de identificare a retetelor;

Transformarea ingredientelor intr-un format care poate fi utilizat de algoritmi;

Eliminarea cantitatilor, unitatilor de masura si a informatiilor care nu sunt relevante pentru compararea ingredientelor;

Normalizarea textului.

In urma procesului de curatare a datelor, au ramas 13.493 de retete.

Functionalitatile aplicatiei

Crearea unui cont si autentificarea;

Completarea si modificarea chestionarului de preferinte;

Cautarea retetelor pe baza ingredientelor disponibile;

Introducerea ingredientelor in diferite limbi;

Afisarea ingredientelor disponibile si a celor lipsa;

Vizualizarea instructiunilor de preparare;

Filtrarea retetelor in functie de timpul disponibil;

Acordarea de ratinguri de la 1 la 5 stele;

Adaugarea retetelor la favorite;

Vizualizarea istoricului cautarilor;

Generarea recomandarilor personalizate;

Selectarea metodei de recomandare;

Vizualizarea detaliilor tehnice ale recomandarilor.

Algoritmi implementati

1. TF-IDF si Cosine Similarity

Aceasta metoda este utilizata pentru cautarea retetelor pe baza ingredientelor introduse de utilizator.

TF-IDF permite reprezentarea ingredientelor sub forma unor vectori numerici, tinand cont de frecventa ingredientelor intr-o reteta si de cat de comune sau rare sunt acestea in intregul dataset.

Am utilizat atat cuvinte individuale (unigrams), cat si combinatii de doua cuvinte consecutive (bigrams), pentru a reprezenta mai bine ingredientele.

Ingredientele introduse de utilizator sunt transformate intr-un vector folosind acelasi model TF-IDF.

Ulterior, folosim Cosine Similarity pentru a calcula similaritatea dintre vectorul utilizatorului si vectorul fiecarei retete.

Retetele sunt ordonate descrescator in functie de scorul de similaritate obtinut.

2. Based on Your Preferences

Aceasta metoda se bazeaza pe informatiile completate de utilizator in cadrul chestionarului de preferinte.

Chestionarul permite selectarea urmatoarelor informatii:

Tipul de dieta;

Bucatariile preferate;

Ingredientele preferate;

Ingredientele care trebuie evitate;

Nivelul de experienta in bucatarie;

Timpul disponibil pentru prepararea retetelor.

Pentru calcularea scorului am stabilit urmatoarele ponderi:

Criteriu

Pondere

Ingrediente preferate

50%

Bucatarii preferate

30%

Nivel de experienta

20%

Dieta, ingredientele care trebuie evitate si timpul disponibil sunt utilizate ca restrictii de filtrare.

In cazul in care utilizatorul nu completeaza toate criteriile care contribuie la scor, ponderile sunt recalculate proportional pentru criteriile disponibile.

3. Based on Your Favorites and Ratings - Content-Based Filtering

Aceasta metoda genereaza recomandari pe baza retetelor la care utilizatorul a acordat ratinguri sau pe care le-a adaugat la favorite.

Pentru fiecare reteta evaluata folosim vectorul TF-IDF calculat anterior si ii atribuim o pondere in functie de rating.

Rating

Pondere

1 stea

-2

2 stele

-1

3 stele

0

4 stele

1

5 stele

2

Adaugarea unei retete la favorite contribuie cu o pondere pozitiva de 1.

Prin combinarea vectorilor ponderati obtinem un vector care reprezinta profilul utilizatorului.

Folosim Cosine Similarity pentru a compara acest vector cu vectorii celorlalte retete si pentru a identifica retetele care se potrivesc cel mai bine cu preferintele utilizatorului.

4. Bayesian Popularity

Aceasta metoda recomanda retete pe baza ratingurilor acordate de utilizatorii aplicatiei.

Am ales sa utilizam media bayesiana deoarece o medie aritmetica simpla nu tine cont de numarul ratingurilor primite.

De exemplu, o reteta care are doua ratinguri de 5 stele nu ar trebui sa fie considerata automat mai buna decat o reteta care are 100 de ratinguri si o medie de 4,8 stele.

Formula utilizata este:

Score = (v * R + m * C) / (v + m)

Unde:

v - numarul ratingurilor primite de reteta;

R - media ratingurilor retetei;

m - parametrul de ponderare, stabilit la 5;

C - media globala a ratingurilor.

Astfel, scorul obtinut tine cont atat de valoarea ratingurilor, cat si de numarul acestora.

5. K-Nearest Neighbors (KNN)

KNN este o metoda de Collaborative Filtering care identifica utilizatori cu preferinte asemanatoare.

Pentru implementarea algoritmului construim o matrice in care liniile reprezinta utilizatorii, coloanele reprezinta retetele, iar valorile reprezinta ratingurile acordate.

Etapele algoritmului sunt:

Identificarea utilizatorilor care au evaluat cel putin doua retete in comun.

Calcularea similaritatii dintre utilizatori folosind Cosine Similarity.

Ajustarea similaritatii in functie de numarul retetelor evaluate in comun.

Selectarea a maximum 5 utilizatori similari.

Estimarea ratingurilor pentru retetele pe care utilizatorul curent nu le-a evaluat.

Ordonarea retetelor in functie de ratingurile estimate.

Pentru estimarea ratingurilor tinem cont de similaritatea dintre utilizatori, ratingurile acordate si mediile ratingurilor acestora.

6. Singular Value Decomposition (SVD)

SVD este o metoda de Collaborative Filtering care permite identificarea unor tipare ascunse in matricea de ratinguri.

La fel ca in cazul algoritmului KNN, construim o matrice utilizatori-retete.

Pentru fiecare utilizator calculam media ratingurilor si scadem aceasta medie din ratingurile acordate. Pozitiile pentru care nu exista ratinguri sunt completate cu zero.

Matricea obtinuta este descompusa in trei matrici:

U - reprezinta relatia dintre utilizatori si factorii latenti;

Sigma - contine valorile singulare care indica importanta factorilor latenti;

Vt - reprezinta relatia dintre factorii latenti si retete.

Pastram factorii latenti cei mai importanti si reconstruim matricea prin inmultirea celor trei matrici reduse.

Ulterior, adaugam media ratingurilor fiecarui utilizator si limitam valorile estimate la intervalul 1-5.

Astfel, putem estima ratingurile pe care utilizatorul le-ar putea acorda retetelor pe care nu le-a evaluat inca.

7. Hybrid Recommendation

Algoritmul hibrid combina rezultatele obtinute de la celelalte metode de recomandare.

Am stabilit urmatoarele ponderi:

Metoda de recomandare

Pondere

Based on Your Preferences

25%

Based on Your Favorites and Ratings

30%

KNN

20%

SVD

15%

Bayesian Popularity

10%

Deoarece algoritmii returneaza scoruri diferite, acestea sunt normalizate in intervalul 0-1.

Pentru fiecare reteta, inmultim scorurile normalizate cu ponderile algoritmilor corespunzatori si adunam rezultatele pentru a obtine scorul final.

In cazul in care anumiti algoritmi nu pot furniza recomandari, ponderile algoritmilor disponibili sunt recalculate proportional.

Retetele sunt ordonate descrescator in functie de scorul final obtinut.

Modelul utilizatorului

Pentru stocarea informatiilor despre utilizatori am utilizat o baza de date SQLite.

Principalele tabele ale bazei de date sunt:

Tabel

Descriere

users

Datele conturilor utilizatorilor

ratings

Ratingurile acordate retetelor

favorites

Retetele adaugate la favorite

user_preferences

Preferintele completate in chestionar

search_history

Istoricul cautarilor

Parolele utilizatorilor sunt stocate sub forma de hash.

Informatiile colectate sunt utilizate pentru construirea profilului utilizatorului si generarea recomandarilor personalizate.

Cold Start

User Cold Start

Atunci cand un utilizator isi creeaza un cont, acesta nu are ratinguri sau retete favorite.

Pentru a putea primi recomandari inca de la inceput, utilizatorul poate completa chestionarul de preferinte sau poate utiliza metoda bazata pe popularitatea retetelor, daca exista ratinguri in sistem.

Pe masura ce utilizatorul acorda ratinguri si adauga retete la favorite, celelalte metode de recomandare devin disponibile, in functie de informatiile existente.

Item Cold Start

O reteta noua, care nu a primit inca ratinguri, poate fi recomandata prin metodele bazate pe continut si preferinte, deoarece acestea utilizeaza caracteristicile retetei si nu depind de ratingurile primite de aceasta.

Long Tail

Dataset-ul contine un numar mare de retete, dintre care multe nu au primit ratinguri.

Daca am utiliza doar metoda bazata pe popularitate, utilizatorii ar primi in principal recomandari pentru retetele deja evaluate.

Prin utilizarea metodelor bazate pe continut si preferinte, utilizatorii pot descoperi si retete mai putin populare, dar care se potrivesc cu ingredientele sau preferintele lor.

Nu am implementat un algoritm dedicat pentru Long Tail, aceasta problema fiind abordata indirect prin utilizarea mai multor metode de recomandare.

Functionalitati suplimentare

Traducerea ingredientelor

Deoarece dataset-ul utilizat contine retete in limba engleza, am implementat o functionalitate care permite introducerea ingredientelor si in alte limbi.

Pentru aceasta functionalitate folosim Langdetect pentru identificarea limbii si MyMemoryTranslator pentru traducerea ingredientelor in limba engleza.

Ingredientele traduse sunt verificate in raport cu vocabularul utilizat de modelul TF-IDF.

De asemenea, am utilizat un mecanism de cache pentru a evita traducerea repetata a acelorasi cautari.

Estimarea timpului de preparare

Dataset-ul nu contine o coloana dedicata timpului de preparare.

Din acest motiv, am implementat o metoda de estimare a timpului pe baza informatiilor disponibile in instructiunile retetelor.

Utilizatorii pot filtra retetele in functie de timpul pe care il au la dispozitie.

Timpul afisat reprezinta o estimare si poate fi diferit de timpul real necesar prepararii retetei.

Structura proiectului

app.py - fisierul principal al aplicatiei Flask;

recommender.py - cautarea folosind TF-IDF si Cosine Similarity;

preference_recommender.py - recomandari bazate pe preferinte;

personalized_recommender.py - recomandari bazate pe favorite si ratinguri;

popularity_recommender.py - implementarea metodei Bayesian Popularity;

collaborative_recommender.py - implementarea algoritmului KNN;

svd_recommender.py - implementarea algoritmului SVD;

hybrid_recommender.py - implementarea algoritmului hibrid;

translator.py - traducerea ingredientelor;

database.py - gestionarea bazei de date;

auth.py - inregistrarea si autentificarea utilizatorilor;

ratings.py - gestionarea ratingurilor;

favorites.py - gestionarea retetelor favorite;

preferences.py - gestionarea preferintelor;

search_history.py - gestionarea istoricului cautarilor;

templates/ - paginile HTML ale aplicatiei;

static/ - fisierele CSS, JavaScript si imaginile;

data/ - dataset-ul utilizat;

requirements.txt - dependintele necesare pentru rularea aplicatiei.

Instalarea si rularea aplicatiei

1. Crearea mediului virtual

python3 -m venv venv

2. Activarea mediului virtual

Linux / WSL:

source venv/bin/activate

Windows:

venv\Scripts\activate

3. Instalarea dependentelor

pip install -r requirements.txt

4. Configurarea aplicatiei

Dataset-ul trebuie sa fie disponibil in directorul data/, sub numele recipes.csv.

Cheia secreta utilizata de aplicatia Flask trebuie configurata local, fara a fi publicata in repository.

5. Pornirea aplicatiei

python app.py

Aplicatia poate fi accesata din browser la adresa:

http://127.0.0.1:5000

Scenarii de utilizare

Scenariul 1 - Cautarea dupa ingrediente

Utilizatorul introduce ingredientele pe care le are la dispozitie, de exemplu cartofi, usturoi si rozmarin.

Aplicatia traduce ingredientele in limba engleza, construieste vectorul TF-IDF si afiseaza retetele in functie de similaritatea calculata.

Scenariul 2 - Utilizator nou

Utilizatorul isi creeaza un cont si completeaza chestionarul de preferinte.

Chiar daca acesta nu a acordat ratinguri, aplicatia poate genera recomandari pe baza informatiilor completate in chestionar.

Scenariul 3 - Recomandari personalizate

Utilizatorul acorda ratinguri mai multor retete si adauga retete la favorite.

Pe baza acestor interactiuni, aplicatia construieste profilul utilizatorului si genereaza recomandari personalizate.

In functie de datele disponibile, utilizatorul poate selecta si metodele KNN, SVD sau Hybrid Recommendation pentru a compara rezultatele obtinute.
