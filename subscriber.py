import tkinter as tk
import customtkinter as ctk
import paho.mqtt.client as mqtt

from paho.mqtt.enums import CallbackAPIVersion
from queue import Queue, Empty
from datetime import datetime

import tema_ui as ui


# ==============================
# CONFIGURAREA CONSTANTELOR
# ==============================

NUMAR_SALOANE = 5
NUMAR_PATURI = 4

# Configurarea conexiunii MQTT
BROKER_IP = "192.168.1.10"
PORT = 1883
TOPIC = "myTopic"

# Coada pentru transferul mesajelor catre interfata grafica
coada_mesaje = Queue()


# ==============================
# DECODIFICAREA MESAJULUI
# ==============================

def decodeaza_mesaj(mesaj):

    date = {}

    # Separarea saloanelor
    saloane = mesaj.split(";")

    for salon in saloane:

        # Separarea identificatorului de valorile senzorilor
        identificator, valori = salon.split(":")

        numar_salon = int(identificator[1:])

        paturi = []

        # Separarea valorilor senzorilor
        for valoare in valori.split(","):
            paturi.append(int(valoare))

        # Verificarea identificatorului
        if identificator != f"S{numar_salon}":
            raise ValueError("Identificator invalid")

        # Verificarea numarului salonului
        if not 1 <= numar_salon <= NUMAR_SALOANE:
            raise ValueError("Numar salon invalid")

        # Verificarea numarului de paturi
        if len(paturi) != NUMAR_PATURI:
            raise ValueError("Numar paturi invalid")

        # Verificarea valorilor senzorilor
        for valoare in paturi:
            if valoare not in (0, 1):
                raise ValueError("Valoare senzor invalida")

        # Salvarea datelor salonului
        date[numar_salon] = paturi

    return date


# ==============================
# CALCULUL GRADULUI DE OCUPARE
# ==============================

def calculeaza_ocupare(paturi):

    # Calcularea numarului de paturi ocupate
    paturi_ocupate = sum(paturi)

    # Calcularea procentului de ocupare
    grad_ocupare = (paturi_ocupate / NUMAR_PATURI) * 100

    return grad_ocupare


# ==============================
# FUNCTII CALLBACK MQTT
# ==============================

# Callback pentru conectarea la broker
def on_connect(client, userdata, flags, reason_code, properties):

    print(f"Connected with result code {reason_code}")

    # Abonarea la topic daca a reusit conectarea
    if not reason_code.is_failure:
        client.subscribe(TOPIC)


# Callback pentru receptionarea mesajelor MQTT
def on_message(client, userdata, msg):

    try:

        # Transformarea mesajului din bytes in text
        mesaj = msg.payload.decode("utf-8")

        print(f"\nMesaj receptionat: {mesaj}")

        # Decodificarea mesajului
        date = decodeaza_mesaj(mesaj)

        # Adaugarea datelor in coada de mesaje
        coada_mesaje.put((mesaj, date))

        # Afisarea datelor in terminal
        for numar_salon, paturi in date.items():

            grad_ocupare = calculeaza_ocupare(paturi)

            print(f"Salon {numar_salon}: {paturi}")
            print(f"Grad de ocupare: {grad_ocupare:.0f}%")

    except ValueError:

        print("Mesaj receptionat invalid!")


# ==============================
# ACTUALIZAREA SALOANELOR
# ==============================

def actualizeaza_salon(numar_salon, paturi):

    # Desenarea cardului salonului (inel, insigna de stare, paturi)
    ui.deseneaza_salon(carduri[numar_salon - 1], paturi)

    # Memorarea ultimelor date primite pentru acest salon
    ultimele_date[numar_salon] = paturi

    actualizeaza_total()


def actualizeaza_total():

    # Totalul se calculeaza doar din saloanele pentru care exista date
    ocupate = sum(sum(p) for p in ultimele_date.values())
    total_paturi = len(ultimele_date) * NUMAR_PATURI

    if total_paturi == 0:
        return

    procent = ocupate * 100 / total_paturi

    ui.deseneaza_inel(inel_total, procent, ui.nivel(procent)[2], sub="total")

    eticheta_libere.configure(text=str(total_paturi - ocupate))
    eticheta_ocupate.configure(text=str(ocupate))
    eticheta_ultim.configure(text=f"Ultimul mesaj · {datetime.now():%H:%M:%S}")


# ==============================
# ACTUALIZAREA LOG-ULUI
# ==============================

def actualizeaza_log(mesaj, date):

    # Preluarea orei curente
    ora = datetime.now().strftime("%H:%M:%S")

    # Permitem scrierea in zona LOG
    log_mesaje.configure(state="normal")

    # La primul mesaj se sterge textul initial
    if log_gol[0]:
        log_mesaje.delete("1.0", tk.END)
        log_gol[0] = False

    # Afisarea orei si a mesajului MQTT
    log_mesaje.insert(
        tk.END,
        f"[{ora}] Mesaj receptionat:\n"
    )

    log_mesaje.insert(tk.END, mesaj + "\n")

    # Afisarea gradului de ocupare pentru fiecare salon
    for numar_salon, paturi in date.items():

        grad_ocupare = calculeaza_ocupare(paturi)

        log_mesaje.insert(
            tk.END,
            f"Salon {numar_salon}: {grad_ocupare:.0f}% ocupat\n"
        )

    # Separarea mesajelor receptionate
    log_mesaje.insert(tk.END, "-" * 55 + "\n")

    # Derularea automata la ultimul mesaj
    log_mesaje.see(tk.END)

    # Impiedicarea modificarii manuale a LOG-ului
    log_mesaje.configure(state="disabled")


def goleste_log():

    log_mesaje.configure(state="normal")
    log_mesaje.delete("1.0", tk.END)
    log_mesaje.insert("1.0", "Jurnal gol.")
    log_mesaje.configure(state="disabled")
    log_gol[0] = True


# ==============================
# PROCESAREA MESAJELOR
# ==============================

def proceseaza_mesaje():

    while True:

        try:

            # Extragerea unui mesaj din coada
            mesaj, date = coada_mesaje.get_nowait()

        except Empty:

            # Daca nu mai exista mesaje, iesim din bucla
            break

        # Actualizarea saloanelor incluse in mesaj
        for numar_salon, paturi in date.items():

            actualizeaza_salon(numar_salon, paturi)

        # Actualizarea LOG-ului
        actualizeaza_log(mesaj, date)

    # Reverificarea cozii dupa 100 ms
    fereastra.after(100, proceseaza_mesaje)


# Actualizarea periodica a starii conexiunii
def actualizeaza_conexiune():

    ui.seteaza_conexiune(eticheta_conexiune, mqttc.is_connected())

    fereastra.after(500, actualizeaza_conexiune)


# ==============================
# INITIALIZAREA VARIABILELOR
# ==============================

carduri = []
ultimele_date = {}
log_gol = [True]


# ==============================
# CREAREA FERESTREI PRINCIPALE
# ==============================

fereastra = ctk.CTk()

fereastra.title("Spital IoT - Subscriber")

fereastra.geometry("1020x800")
fereastra.minsize(960, 760)

ui.pregateste_grila(fereastra)

eticheta_conexiune = ui.antet(fereastra, "Subscriber · monitorizare ocupare")


# ==============================
# CARDURILE SALOANELOR
# ==============================

for i in range(NUMAR_SALOANE):

    carduri.append(ui.card_salon(fereastra, i, NUMAR_PATURI))


# ==============================
# CARDUL "TOTAL SPITAL"
# ==============================

rand, coloana = ui.pozitie(NUMAR_SALOANE)

panou_total = ctk.CTkFrame(fereastra, fg_color=ui.CARD2, corner_radius=18,
                           border_width=1, border_color=ui.LINE)
panou_total.grid(row=rand, column=coloana, sticky="nsew", padx=10, pady=10)

ctk.CTkLabel(panou_total, text="Total spital", font=(ui.F, 15, "bold"),
             text_color=ui.INK).pack(anchor="w", padx=16, pady=(14, 0))

mijloc_total = ctk.CTkFrame(panou_total, fg_color="transparent")
mijloc_total.pack(fill="both", expand=True, padx=14, pady=(8, 14))

inel_total = tk.Canvas(mijloc_total, width=110, height=110,
                       bg=ui.CARD2, highlightthickness=0)
inel_total.pack(side="left", padx=(2, 12))
ui.deseneaza_inel(inel_total, None, ui.NA, sub="total")

cifre = ctk.CTkFrame(mijloc_total, fg_color="transparent")
cifre.pack(side="left", fill="both", expand=True)

eticheta_libere = ctk.CTkLabel(cifre, text="–", font=(ui.F, 28, "bold"),
                               text_color=ui.FREE, height=30)
eticheta_libere.pack(anchor="w")
ctk.CTkLabel(cifre, text="paturi libere", font=(ui.F, 11),
             text_color=ui.MUTED).pack(anchor="w")

eticheta_ocupate = ctk.CTkLabel(cifre, text="–", font=(ui.F, 28, "bold"),
                                text_color=ui.BUSY, height=30)
eticheta_ocupate.pack(anchor="w")
ctk.CTkLabel(cifre, text="paturi ocupate", font=(ui.F, 11),
             text_color=ui.MUTED).pack(anchor="w")

eticheta_ultim = ctk.CTkLabel(cifre, text="Se asteapta date", font=(ui.F, 11),
                              text_color=ui.MUTED, anchor="w")
eticheta_ultim.pack(anchor="w", pady=(8, 0))


# ==============================
# CREAREA SUBMODULULUI LOG
# ==============================

panou_log = ctk.CTkFrame(fereastra, fg_color=ui.CARD, corner_radius=14,
                         border_width=1, border_color=ui.LINE)
panou_log.grid(row=3, column=0, columnspan=3, sticky="ew", padx=20, pady=(0, 16))

antet_log = ctk.CTkFrame(panou_log, fg_color="transparent")
antet_log.pack(fill="x", padx=14, pady=(8, 0))

# Titlul zonei LOG
ctk.CTkLabel(antet_log, text="LOG - Mesaje receptionate",
             font=(ui.F, 13, "bold"), text_color=ui.INK).pack(side="left")

ctk.CTkButton(antet_log, text="Goleste", width=70, height=24,
              fg_color="transparent", text_color=ui.ACCENT,
              hover_color=ui.CARD2, command=goleste_log).pack(side="right")

# Zona de text cu bara de derulare
log_mesaje = ctk.CTkTextbox(panou_log, height=100, fg_color=ui.BG,
                            text_color=ui.MUTED, font=("Consolas", 11),
                            corner_radius=10)
log_mesaje.pack(fill="x", padx=12, pady=(4, 12))
log_mesaje.insert("1.0", "Niciun mesaj receptionat.")
log_mesaje.configure(state="disabled")


# ==============================
# CONFIGURAREA CLIENTULUI MQTT
# ==============================

# Crearea clientului MQTT
mqttc = mqtt.Client(CallbackAPIVersion.VERSION2)

# Asocierea functiilor callback
mqttc.on_connect = on_connect
mqttc.on_message = on_message

# Conectarea la broker (non-blocanta: interfata porneste chiar daca brokerul nu raspunde)
mqttc.connect_async(BROKER_IP, PORT, 60)

# Pornirea buclei de comunicatie MQTT
mqttc.loop_start()

# Pornirea procesarii periodice a mesajelor
fereastra.after(100, proceseaza_mesaje)
fereastra.after(500, actualizeaza_conexiune)


# ==============================
# RULAREA APLICATIEI
# ==============================

try:

    fereastra.mainloop()

finally:

    # Deconectarea de la broker
    mqttc.disconnect()

    # Oprirea buclei MQTT
    mqttc.loop_stop()
