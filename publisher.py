import math
import random
import time
import customtkinter as ctk
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

import tema_ui as ui

NUMAR_SALOANE = 5
NUMAR_PATURI = 4
BROKER_IP = "192.168.1.10"
PORT = 1883
TOPIC = "myTopic"


# Generarea valorilor aleatoare ale senzorilor
def genereaza_date():
    date = []

    for i in range(NUMAR_SALOANE):
        salon = []

        for j in range(NUMAR_PATURI):
            valoare = random.randint(0, 1)
            salon.append(valoare)

        date.append(salon)

    return date


# Afisarea unui mesaj de stare in partea de jos a ferestrei
def afiseaza_mesaj(text):
    print(text)
    eticheta_mesaj.configure(text=text)


# Redesenarea unui salon cu valorile curente
def deseneaza_salon(i):
    ui.deseneaza_salon(carduri[i], date[i])


# Actualizarea valorilor senzorilor
def actualizeaza_date():
    global date

    date = genereaza_date()

    for i in range(NUMAR_SALOANE):
        deseneaza_salon(i)


# Comutarea manuala a unui pat (liber <-> ocupat)
def comuta_pat(i, j):
    date[i][j] = 1 - date[i][j]
    deseneaza_salon(i)


def construieste_mesaj():
    saloane_selectate = []

    for i in range(NUMAR_SALOANE):

        if selectii[i].get():

            valori = []

            for j in range(NUMAR_PATURI):
                valori.append(str(date[i][j]))

            salon = f"S{i + 1}:" + ",".join(valori)

            saloane_selectate.append(salon)

    mesaj = ";".join(saloane_selectate)

    return mesaj


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected with result code {reason_code}")


def publica_mesaj():
    mesaj = construieste_mesaj()

    if mesaj == "":
        afiseaza_mesaj("Niciun salon selectat!")
        return

    if not mqttc.is_connected():
        afiseaza_mesaj("Brokerul MQTT nu este conectat!")
        return

    rezultat = mqttc.publish(TOPIC, mesaj)

    if rezultat.rc == mqtt.MQTT_ERR_SUCCESS:
        afiseaza_mesaj(f"Mesaj trimis spre publicare: {mesaj}")
    else:
        afiseaza_mesaj("Eroare la publicarea mesajului!")


def publicare_automata(interval_ms):
    global id_automat, moment_urmator

    actualizeaza_date()
    publica_mesaj()

    moment_urmator = time.monotonic() + interval_ms / 1000

    id_automat = fereastra.after(
        interval_ms, publicare_automata, interval_ms
    )


def porneste_automat():
    global id_automat

    if id_automat is not None:
        return

    try:
        interval = int(camp_interval.get())

        if interval <= 0:
            afiseaza_mesaj("Intervalul trebuie sa fie pozitiv!")
            return

    except ValueError:
        afiseaza_mesaj("Introdu un interval valid!")
        return

    camp_interval.configure(state="disabled")
    buton_start.configure(state="disabled")
    buton_stop.configure(state="normal")

    publicare_automata(interval * 1000)


def opreste_automat():
    global id_automat

    if id_automat is not None:
        fereastra.after_cancel(id_automat)
        id_automat = None

    camp_interval.configure(state="normal")
    buton_start.configure(state="normal")
    buton_stop.configure(state="disabled")


# Actualizarea periodica a starii conexiunii si a numaratorii inverse
def actualizeaza_stare():
    ui.seteaza_conexiune(eticheta_conexiune, mqttc.is_connected())

    if id_automat is not None:
        ramase = max(0, math.ceil(moment_urmator - time.monotonic()))
        eticheta_automat.configure(
            text=f"● Urmatorul mesaj in {ramase} s", text_color=ui.FREE
        )
    else:
        eticheta_automat.configure(
            text="● Publicare automata oprita", text_color=ui.MUTED
        )

    fereastra.after(500, actualizeaza_stare)


# Initializarea variabilelor
date = genereaza_date()
carduri = []
selectii = []
id_automat = None
moment_urmator = 0


# Crearea ferestrei principale
fereastra = ctk.CTk()
fereastra.title("Spital IoT - Publisher")
fereastra.geometry("1020x700")
fereastra.minsize(960, 660)
ui.pregateste_grila(fereastra)
fereastra.grid_rowconfigure(3, weight=0)

eticheta_conexiune = ui.antet(fereastra, "Publisher · simulare senzori")


# Cardurile saloanelor (valori senzori + selectare)
for i in range(NUMAR_SALOANE):

    selectie = ctk.BooleanVar(value=True)
    selectii.append(selectie)

    card = ui.card_salon(fereastra, i, NUMAR_PATURI, comuta_pat, selectie)
    ui.deseneaza_salon(card, date[i])
    carduri.append(card)


# Cardul de control (publicare manuala / automata)
rand, coloana = ui.pozitie(NUMAR_SALOANE)

panou = ctk.CTkFrame(fereastra, fg_color=ui.CARD2, corner_radius=18,
                     border_width=1, border_color=ui.LINE)
panou.grid(row=rand, column=coloana, sticky="nsew", padx=10, pady=10)

ctk.CTkLabel(panou, text="Publicare", font=(ui.F, 15, "bold"),
             text_color=ui.INK).pack(anchor="w", padx=16, pady=(14, 8))

rand_butoane = ctk.CTkFrame(panou, fg_color="transparent")
rand_butoane.pack(fill="x", padx=12)

ctk.CTkButton(
    rand_butoane, text="Publica acum", height=40, corner_radius=10,
    fg_color=ui.ACCENT, text_color=ui.BG, hover_color="#7dd3fc",
    font=(ui.F, 13, "bold"), command=publica_mesaj
).pack(side="left", expand=True, fill="x", padx=4)

ctk.CTkButton(
    rand_butoane, text="Date noi", height=40, corner_radius=10,
    fg_color=ui.CARD, border_width=1, border_color=ui.LINE,
    hover_color=ui.LINE, text_color=ui.INK, command=actualizeaza_date
).pack(side="left", expand=True, fill="x", padx=4)

rand_interval = ctk.CTkFrame(panou, fg_color="transparent")
rand_interval.pack(fill="x", padx=16, pady=(14, 6))

ctk.CTkLabel(rand_interval, text="Automat la fiecare", text_color=ui.MUTED,
             font=(ui.F, 12)).pack(side="left")

camp_interval = ctk.CTkEntry(rand_interval, width=54, height=32, justify="center",
                             fg_color=ui.CARD, border_color=ui.LINE, text_color=ui.INK)
camp_interval.pack(side="left", padx=8)
camp_interval.insert(0, "5")

ctk.CTkLabel(rand_interval, text="s", text_color=ui.MUTED,
             font=(ui.F, 12)).pack(side="left")

rand_auto = ctk.CTkFrame(panou, fg_color="transparent")
rand_auto.pack(fill="x", padx=12)

buton_start = ctk.CTkButton(
    rand_auto, text="Porneste", height=38, corner_radius=10,
    fg_color=ui.FREE_D, border_width=1, border_color=ui.FREE,
    text_color=ui.FREE, hover_color="#1a5244", command=porneste_automat
)
buton_start.pack(side="left", expand=True, fill="x", padx=4)

buton_stop = ctk.CTkButton(
    rand_auto, text="Opreste", height=38, corner_radius=10,
    fg_color=ui.BUSY_D, border_width=1, border_color=ui.BUSY,
    text_color=ui.BUSY, hover_color="#5e2a38", state="disabled", command=opreste_automat
)
buton_stop.pack(side="left", expand=True, fill="x", padx=4)

eticheta_automat = ctk.CTkLabel(panou, text="● Publicare automata oprita",
                                text_color=ui.MUTED, font=(ui.F, 12))
eticheta_automat.pack(anchor="w", padx=18, pady=(10, 0))

eticheta_mesaj = ctk.CTkLabel(
    fereastra, text="Apasa un pat pentru a-l comuta · comutatorul fiecarui salon decide daca este trimis.",
    font=("Consolas", 11), text_color=ui.MUTED, anchor="w"
)
eticheta_mesaj.grid(row=3, column=0, columnspan=3, sticky="ew", padx=24, pady=(0, 12))


# Initializarea clientului MQTT
mqttc = mqtt.Client(CallbackAPIVersion.VERSION2)
mqttc.on_connect = on_connect

# Conectarea la broker (non-blocanta: interfata porneste chiar daca brokerul nu raspunde)
mqttc.connect_async(BROKER_IP, PORT, 60)

# Pornirea buclei MQTT
mqttc.loop_start()

fereastra.after(500, actualizeaza_stare)

# Rularea interfetei grafice
try:
    fereastra.mainloop()
finally:
    mqttc.disconnect()
    mqttc.loop_stop()
