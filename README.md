
# Smart Recipe Recommender

## Descrierea proiectului

Smart Recipe Recommender este o aplicatie web care are ca scop recomandarea de retete culinare in functie de ingredientele disponibile, preferintele utilizatorilor si interactiunile acestora cu retetele din aplicatie.

Am pornit de la o problema des intalnita in viata de zi cu zi, si anume alegerea unei retete atunci cand avem anumite ingrediente disponibile, dar nu stim ce am putea prepara cu acestea.

Pe langa cautarea dupa ingrediente, am implementat mai multe metode de recomandare, astfel incat utilizatorii sa poata primi sugestii personalizate in functie de preferintele lor, de retetele favorite, de ratingurile acordate si de interactiunile celorlalti utilizatori.

---

## Tehnologii utilizate

- Python
- Flask
- HTML, CSS si JavaScript
- SQLite
- Pandas
- NumPy
- Scikit-learn
- Flask-Login
- Deep Translator
- Langdetect

---

## Dataset utilizat

Pentru acest proiect am utilizat un dataset de retete culinare disponibil pe platforma Kaggle.

Dataset-ul contine urmatoarele coloane principale:

| Coloana | Descriere |
| --- | --- |
| `Title` | Numele retetei |
| `Ingredients` | Lista ingredientelor |
| `Instructions` | Instructiunile de preparare |
| `Image_Name` | Numele imaginii asociate retetei |
| `Cleaned_Ingredients` | Lista ingredientelor prelucrate |

### Preprocesarea datelor

Inainte de utilizarea datelor in cadrul algoritmilor, am realizat urmatoarele operatii:

- Eliminarea inregistrarilor care contin valori lipsa;
- Redenumirea coloanei de identificare a retetelor;
- Transformarea ingredientelor intr-un format potrivit pentru algoritmi;
- Eliminarea cantitatilor si a unitatilor de masura;
- Eliminarea informatiilor care nu sunt relevante pentru compararea ingredientelor;
- Normalizarea textului.

### Rezultatele preprocesarii

| Caracteristica | Valoare |
| --- | ---: |
| Numar initial de retete | 13.501 |
| Numar de retete eliminate | 8 |
| Numar final de retete | 13.493 |

---

## Functionalitatile aplicatiei

- Crearea unui cont si autentificarea;
- Completarea si modificarea chestionarului de preferinte;
- Cautarea retetelor pe baza ingredientelor disponibile;
- Introducerea ingredientelor in diferite limbi;
- Afisarea ingredientelor disponibile si a celor lipsa;
- Vizualizarea instructiunilor de preparare;
- Filtrarea retetelor in functie de timpul disponibil;
- Acordarea de ratinguri de la 1 la 5 stele;
- Adaugarea retetelor la favorite;
- Vizualizarea istoricului cautarilor;
- Generarea recomandarilor personalizate;
- Selectarea metodei de recomandare;
- Vizualizarea detaliilor tehnice ale recomandarilor.

---

## Algoritmi implementati

### 1. TF-IDF si Cosine Similarity

Aceasta metoda este utilizata pentru cautarea retetelor pe baza ingredientelor introduse de utilizator.

TF-IDF permite reprezentarea ingredientelor sub forma unor vectori numerici, tinand cont de frecventa ingredientelor intr-o reteta si de cat de comune sau rare sunt acestea in intregul dataset.

Am utilizat atat cuvinte individuale (unigrams), cat si combinatii de doua cuvinte consecutive (bigrams), pentru a reprezenta mai bine ingredientele.

Etapele algoritmului sunt:

1. Preprocesarea ingredientelor din dataset.
2. Construirea matricei TF-IDF.
3. Transformarea ingredientelor introduse de utilizator intr-un vector TF-IDF.
4. Calcularea similaritatii dintre vectorul utilizatorului si vectorul fiecarei retete folosind Cosine Similarity.
5. Ordonarea retetelor descrescator in functie de similaritatea obtinuta.

Cu cat valoarea similaritatii este mai apropiata de 1, cu atat reteta este mai asemanatoare cu ingredientele introduse de utilizator.

### 2. Based on Your Preferences

Aceasta metoda se bazeaza pe informatiile completate de utilizator in cadrul chestionarului de preferinte.

Chestionarul permite selectarea urmatoarelor informatii:

- Tipul de dieta;
- Bucatariile preferate;
- Ingredientele preferate;
- Ingredientele care trebuie evitate;
- Nivelul de experienta in bucatarie;
- Timpul disponibil pentru prepararea retetelor.

Pentru calcularea scorului am stabilit urmatoarele ponderi:

| Criteriu | Pondere |
| --- | ---: |
| Ingrediente preferate | 50% |
| Bucatarii preferate | 30% |
| Nivel de experienta | 20% |

Dieta, ingredientele care trebuie evitate si timpul disponibil sunt utilizate ca restrictii de filtrare.

In cazul in care utilizatorul nu completeaza toate criteriile care contribuie la scor, ponderile sunt recalculate proportional pentru criteriile disponibile.

### 3. Based on Your Favorites and Ratings - Content-Based Filtering

Aceasta metoda genereaza recomandari pe baza retetelor la care utilizatorul a acordat ratinguri sau pe care le-a adaugat la favorite.

Pentru fiecare reteta evaluata folosim vectorul TF-IDF calculat anterior si ii atribuim o pondere in functie de rating.

| Rating | Pondere |
| --- | ---: |
| 1 stea | -2 |
| 2 stele | -1 |
| 3 stele | 0 |
| 4 stele | 1 |
| 5 stele | 2 |

Adaugarea unei retete la favorite contribuie cu o pondere pozitiva de 1.

Prin combinarea vectorilor ponderati obtinem un vector care reprezinta profilul utilizatorului.

Folosim Cosine Similarity pentru a compara acest vector cu vectorii celorlalte retete si pentru a identifica retetele care se potrivesc cel mai bine cu preferintele utilizatorului.

### 4. Bayesian Popularity

Aceasta metoda recomanda retete pe baza ratingurilor acordate de utilizatorii aplicatiei.

Am ales sa utilizam media bayesiana deoarece o medie aritmetica simpla nu tine cont de numarul ratingurilor primite.

De exemplu, o reteta care are doua ratinguri de 5 stele nu ar trebui sa fie considerata automat mai buna decat o reteta care are 100 de ratinguri si o medie de 4,8 stele.

Formula utilizata este:

```text
Score = (v * R + m * C) / (v + m)
```

Unde:

- `v` - numarul ratingurilor primite de reteta;
- `R` - media ratingurilor retetei;
- `m` - parametrul de ponderare, stabilit la 5;
- `C` - media globala a ratingurilor.

Astfel, scorul obtinut tine cont atat de valoarea ratingurilor, cat si de numarul acestora.

### 5. K-Nearest Neighbors (KNN)

KNN este o metoda de Collaborative Filtering care identifica utilizatori cu preferinte asemanatoare.

Pentru implementarea algoritmului construim o matrice in care liniile reprezinta utilizatorii, coloanele reprezinta retetele, iar valorile reprezinta ratingurile acordate.

Etapele algoritmului sunt:

1. Identificarea utilizatorilor care au evaluat cel putin doua retete in comun.
2. Calcularea similaritatii dintre utilizatori folosind Cosine Similarity.
3. Ajustarea similaritatii in functie de numarul retetelor evaluate in comun.
4. Selectarea a maximum 5 utilizatori similari.
5. Estimarea ratingurilor pentru retetele pe care utilizatorul curent nu le-a evaluat.
6. Ordonarea retetelor descrescator in functie de ratingurile estimate.

Pentru estimarea ratingurilor tinem cont de similaritatea dintre utilizatori, ratingurile acordate si mediile ratingurilor acestora.

### 6. Singular Value Decomposition (SVD)

SVD este o metoda de Collaborative Filtering care permite identificarea unor tipare ascunse in matricea de ratinguri.

La fel ca in cazul algoritmului KNN, construim o matrice utilizatori-retete.

Pentru fiecare utilizator calculam media ratingurilor si scadem aceasta medie din ratingurile acordate. Pozitiile pentru care nu exista ratinguri sunt completate cu zero.

Matricea obtinuta este descompusa in trei matrici:

```text
R = U * Sigma * Vt
```

- `U` - reprezinta relatia dintre utilizatori si factorii latenti;
- `Sigma` - contine valorile singulare care indica importanta factorilor latenti;
- `Vt` - reprezinta relatia dintre factorii latenti si retete.

Pastram factorii latenti cei mai importanti si reconstruim matricea prin inmultirea celor trei matrici reduse.

Ulterior, adaugam media ratingurilor fiecarui utilizator si limitam valorile estimate la intervalul 1-5.

Astfel, putem estima ratingurile pe care utilizatorul le-ar putea acorda retetelor pe care nu le-a evaluat inca.

### 7. Hybrid Recommendation

Algoritmul hibrid combina rezultatele obtinute de la celelalte metode de recomandare.

Am stabilit urmatoarele ponderi:

| Metoda de recomandare | Pondere |
| --- | ---: |
| Based on Your Preferences | 25% |
| Based on Your Favorites and Ratings | 30% |
| KNN | 20% |
| SVD | 15% |
| Bayesian Popularity | 10% |
| **Total** | **100%** |

Deoarece algoritmii returneaza scoruri diferite, acestea sunt normalizate in intervalul 0-1.

Pentru ratingurile estimate folosim urmatoarea formula:

```text
Normalized Score = (Rating - 1) / 4
```

Pentru fiecare reteta, inmultim scorurile normalizate cu ponderile algoritmilor corespunzatori si adunam rezultatele pentru a obtine scorul final.

In cazul in care anumiti algoritmi nu pot furniza recomandari, ponderile algoritmilor disponibili sunt recalculate proportional.

Retetele sunt ordonate descrescator in functie de scorul final obtinut.

---

## Modelul utilizatorului

Pentru stocarea informatiilor despre utilizatori am utilizat o baza de date SQLite.

Principalele tabele ale bazei de date sunt:

| Tabel | Descriere |
| --- | --- |
| `users` | Datele conturilor utilizatorilor |
| `ratings` | Ratingurile acordate retetelor |
| `favorites` | Retetele adaugate la favorite |
| `user_preferences` | Preferintele completate in chestionar |
| `search_history` | Istoricul cautarilor |

Parolele utilizatorilor sunt stocate sub forma de hash.

Informatiile colectate sunt utilizate pentru construirea profilului utilizatorului si generarea recomandarilor personalizate.

Ratingurile si retetele favorite sunt utilizate pentru metoda Content-Based Filtering, iar ratingurile sunt utilizate si de algoritmii KNN, SVD si Bayesian Popularity.

---

## Tratarea problemei Cold Start

### User Cold Start

Atunci cand un utilizator isi creeaza un cont, acesta nu are ratinguri sau retete favorite.

Pentru a putea primi recomandari inca de la inceput, utilizatorul poate completa chestionarul de preferinte sau poate utiliza metoda bazata pe popularitatea retetelor, daca exista ratinguri in sistem.

Pe masura ce utilizatorul acorda ratinguri si adauga retete la favorite, celelalte metode de recomandare devin disponibile, in functie de informatiile existente.

### Item Cold Start

O reteta noua, care nu a primit inca ratinguri, poate fi recomandata prin metodele bazate pe continut si preferinte, deoarece acestea utilizeaza caracteristicile retetei si nu depind de ratingurile primite de aceasta.

---

## Long Tail

Dataset-ul contine un numar mare de retete, dintre care multe nu au primit ratinguri.

Daca am utiliza doar metoda bazata pe popularitate, utilizatorii ar primi in principal recomandari pentru retetele deja evaluate.

Prin utilizarea metodelor bazate pe continut si preferinte, utilizatorii pot descoperi si retete mai putin populare, dar care se potrivesc cu ingredientele sau preferintele lor.

Nu am implementat un algoritm dedicat pentru Long Tail, aceasta problema fiind abordata indirect prin utilizarea mai multor metode de recomandare.

---

## Functionalitati suplimentare

### Traducerea ingredientelor

Deoarece dataset-ul utilizat contine retete in limba engleza, am implementat o functionalitate care permite introducerea ingredientelor si in alte limbi.

Pentru aceasta functionalitate folosim:

- Langdetect pentru identificarea limbii;
- MyMemoryTranslator pentru traducerea ingredientelor in limba engleza;
- Verificarea ingredientelor traduse in raport cu vocabularul TF-IDF;
- Un mecanism de cache pentru a evita traducerea repetata a acelorasi cautari.

De exemplu:

```text
Input: cartofi, usturoi, rozmarin
Traducere: potatoes, garlic, rosemary
```

Algoritmii de recomandare lucreaza cu ingredientele in limba engleza, indiferent de limba in care acestea au fost introduse.

### Estimarea timpului de preparare

Dataset-ul nu contine o coloana dedicata timpului de preparare.

Din acest motiv, am implementat o metoda de estimare a timpului pe baza informatiilor disponibile in instructiunile retetelor.

Utilizatorii pot filtra retetele in functie de timpul pe care il au la dispozitie:

- Maximum 15 minute;
- Maximum 30 de minute;
- Maximum 60 de minute;
- Maximum 120 de minute;
- Fara limita de timp.

Timpul afisat reprezinta o estimare si poate fi diferit de timpul real necesar prepararii retetei.

---

## Structura proiectului

```text
smart-recipe-recommender/
|
|-- app.py
|-- recommender.py
|-- preference_recommender.py
|-- personalized_recommender.py
|-- popularity_recommender.py
|-- collaborative_recommender.py
|-- svd_recommender.py
|-- hybrid_recommender.py
|-- translator.py
|-- database.py
|-- auth.py
|-- ratings.py
|-- favorites.py
|-- preferences.py
|-- search_history.py
|-- requirements.txt
|-- README.md
|
|-- data/
|   |-- recipes.csv
|
|-- templates/
|   |-- index.html
|   |-- login.html
|   |-- register.html
|   |-- onboarding.html
|   |-- for_you.html
|   |-- my_favorites.html
|   |-- my_ratings.html
|   |-- search_history.html
|   |-- navbar.html
|
|-- static/
    |-- images/
    |-- style.css
    |-- onboarding.css
    |-- favorites.js
    |-- ratings.js
    |-- search_history.js
```

Fiecare metoda de recomandare este implementata intr-un fisier separat, pentru o mai buna organizare a codului si pentru a permite modificarea independenta a algoritmilor.

---

## Instalarea si rularea aplicatiei

### 1. Clonarea repository-ului

Se cloneaza repository-ul si se acceseaza directorul proiectului.

### 2. Crearea mediului virtual

```bash
python3 -m venv venv
```

### 3. Activarea mediului virtual

Linux / WSL:

```bash
source venv/bin/activate
```

Windows:

```powershell
venv\Scripts\activate
```

### 4. Instalarea dependentelor

```bash
pip install -r requirements.txt
```

### 5. Configurarea aplicatiei

Dataset-ul trebuie sa fie disponibil in directorul `data/`, sub numele `recipes.csv`.

Cheia secreta utilizata de aplicatia Flask trebuie configurata local, fara a fi publicata in repository.

### 6. Pornirea aplicatiei

```bash
python app.py
```

Dupa pornirea aplicatiei, aceasta poate fi accesata din browser la adresa:

http://127.0.0.1:5000

---

## Scenarii de utilizare

### Scenariul 1 - Cautarea dupa ingrediente

1. Utilizatorul se autentifica in aplicatie.
2. Introduce ingredientele disponibile, de exemplu cartofi, usturoi si rozmarin.
3. Aplicatia traduce ingredientele in limba engleza.
4. Se construieste vectorul TF-IDF si se calculeaza similaritatea.
5. Sunt afisate retetele recomandate.
6. Utilizatorul poate vizualiza ingredientele disponibile, ingredientele lipsa si instructiunile de preparare.

### Scenariul 2 - Utilizator nou (Cold Start)

1. Utilizatorul isi creeaza un cont.
2. Completeaza chestionarul de preferinte.
3. Acceseaza sectiunea For You.
4. Primeste recomandari pe baza preferintelor completate.
5. Poate primi si recomandari bazate pe popularitate, daca exista ratinguri in sistem.

Astfel, utilizatorul poate primi recomandari chiar daca nu are un istoric de interactiuni.

### Scenariul 3 - Recomandari personalizate

1. Utilizatorul cauta diferite retete.
2. Acorda ratinguri si adauga retete la favorite.
3. Acceseaza sectiunea For You.
4. Selecteaza metoda Based on Your Favorites and Ratings.
5. Vizualizeaza recomandarile obtinute pe baza interactiunilor sale.
6. Selecteaza KNN, SVD sau Hybrid Recommendation, daca exista suficiente date.
7. Compara rezultatele obtinute prin diferitele metode de recomandare.
