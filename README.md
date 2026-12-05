# 🏥 Spital IoT – Monitorizarea ocuparii paturilor prin MQTT

**Python · MQTT · CustomTkinter · Paho MQTT · Pillow**

Proiect realizat in cadrul disciplinei IDI, care simuleaza un sistem IoT de monitorizare in timp real a gradului de ocupare a paturilor dintr-un spital.

Aplicatia utilizeaza arhitectura **Publisher–Subscriber**, cu doua interfete grafice care comunica prin intermediul unui broker MQTT in reteaua locala (LAN). Sistemul simuleaza **5 saloane cu cate 4 paturi**, oferind informatii despre disponibilitatea acestora si gradul de ocupare.

## Functionalitati

### Publisher – Simularea senzorilor

- Generarea aleatoare a starii celor 20 de paturi.
- Modificarea manuala a starii fiecarui pat.
- Selectarea saloanelor incluse in mesajele MQTT.
- Publicarea manuala sau automata, la un interval configurabil.
- Afisarea starii conexiunii si a timpului ramas pana la urmatoarea publicare.

### Subscriber – Monitorizarea ocuparii

- Receptionarea, decodificarea si validarea mesajelor MQTT.
- Actualizarea dinamica a starii paturilor si a gradului de ocupare pentru fiecare salon.
- Calcularea numarului total de paturi libere si ocupate pentru saloanele cu date cunoscute.
- Avertizari vizuale in functie de gradul de ocupare.
- Jurnal al mesajelor valide receptionate, cu ora locala si procentele de ocupare.

## Arhitectura sistemului

```mermaid
flowchart LR
    A["Senzori simulati"] --> B["GUI Publisher"]
    B -->|"MQTT Publish"| C["Broker MQTT"]
    C -->|"MQTT Subscribe"| D["GUI Subscriber"]
    D --> E["Monitorizare si jurnal"]
```

Publisher-ul genereaza si publica datele pe un topic MQTT, iar brokerul distribuie mesajele catre Subscriber. Acesta interpreteaza datele si actualizeaza interfata grafica. Aplicatiile pot rula pe calculatoare diferite, conectate la acelasi broker.

Comunicarea MQTT este gestionata intr-un fir de executie separat, iar Subscriber-ul utilizeaza o coada de mesaje pentru transferul datelor catre interfata grafica.

## Formatul mesajelor MQTT

Datele sunt transmise sub forma unui sir de caractere, utilizand un format text propriu:

```text
S1:1,0,1,0;S3:1,1,1,0;S5:0,1,0,0
```

- `S1`, `S3`, `S5` – identificatorii saloanelor selectate.
- `0` – pat liber.
- `1` – pat ocupat.
- `:` – separa identificatorul salonului de valorile senzorilor.
- `,` – separa starile paturilor.
- `;` – separa saloanele.

Subscriber-ul valideaza identificatorii saloanelor, numarul de paturi si valorile binare inainte de actualizarea interfetei.

Gradul de ocupare se calculeaza prin raportul dintre numarul de paturi ocupate si numarul total de paturi, inmultit cu 100.

| Grad de ocupare | Stare |
| --- | --- |
| 0–50% | 🟢 Disponibil |
| 75% | 🟡 Aproape ocupat |
| 100% | 🔴 Complet ocupat |
| Fara date | ⚪ Date indisponibile |

Valorile din tabel sunt cele posibile pentru un salon cu patru paturi. Daca un salon nu este inclus intr-un mesaj, Subscriber-ul pastreaza ultima stare cunoscuta.

## Tehnologii utilizate

| Tehnologie | Rol |
| --- | --- |
| Python 3 | Limbaj de programare |
| MQTT | Protocol de comunicatie |
| Paho MQTT | Client pentru publicarea si receptionarea mesajelor |
| CustomTkinter / Tkinter | Interfete grafice |
| Pillow | Generarea pictogramelor de pat |
| Mosquitto (broker compatibil MQTT) | Intermedierea comunicatiei |

## Structura proiectului

```text
.
├── publisher.py       # Simularea senzorilor si publicarea datelor
├── subscriber.py      # Receptia si monitorizarea datelor
├── tema_ui.py         # Componente grafice comune
├── requirements.txt   # Dependente Python
└── README.md          # Documentatia proiectului
```

## Instalare si configurare

### 1. Cerinte

- Python 3, cu suport Tkinter.
- Broker MQTT pornit si accesibil in retea (de exemplu, Eclipse Mosquitto).
- Acces la adresa IP si portul brokerului.

### 2. Instalarea dependentelor

Din directorul proiectului:

```bash
python -m pip install -r requirements.txt
```

### 3. Configurarea conexiunii MQTT

In fisierele `publisher.py` si `subscriber.py`, se configureaza aceleasi date de conectare:

```python
BROKER_IP = "192.168.1.10"
PORT = 1883
TOPIC = "myTopic"
```

Adresa IP este cea din configuratia proiectului si trebuie adaptata in functie de brokerul utilizat. Portul si topicul trebuie sa coincida cu setarile de comunicatie.

### 4. Rularea aplicatiei

Se porneste mai intai brokerul MQTT, apoi Subscriber-ul si Publisher-ul, in terminale separate:

```bash
python subscriber.py
```

```bash
python publisher.py
```

Dupa conectare, se selecteaza saloanele dorite si se publica datele manual sau se porneste simularea automata (interval implicit: 5 secunde).

> Daca fisierele au alte nume, adapteaza comenzile de rulare. Modulul comun trebuie sa se numeasca `tema_ui.py`.

## Limitari

Aplicatia este un prototip educational: valorile senzorilor sunt simulate, datele si jurnalul sunt pastrate in memorie, iar comunicatia actuala nu configureaza autentificare sau TLS. Gradul total de ocupare este calculat pe baza ultimelor date cunoscute pentru saloanele receptionate.

## Dezvoltari ulterioare

- Integrarea senzorilor fizici de prezenta.
- Istoric persistent al gradului de ocupare.
- Detectarea datelor expirate si notificari automate.
- Securizarea comunicatiei MQTT.

---

**Proiect pentru facultate  – IDI | Sistem IoT de monitorizare a ocuparii paturilor**


### Proiect realizat de:
    - Florea Maria
    - Busca Denisa
    - Boboc Antonio



