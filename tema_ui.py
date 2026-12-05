# ==============================
# TEMA GRAFICA COMUNA (Publisher + Subscriber)
# Necesita: pip install customtkinter pillow paho-mqtt
# ==============================

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageDraw

# Culori
BG, CARD, CARD2, LINE = "#0b1220", "#131d33", "#1a2744", "#24334f"
INK, MUTED = "#e8eefc", "#8ea0c0"
FREE, FREE_D = "#34d399", "#12382f"
BUSY, BUSY_D = "#fb7185", "#44202b"
WARN, WARN_D = "#fbbf24", "#443912"
NA, ACCENT = "#4b5a78", "#38bdf8"
F = "Segoe UI"

ctk.set_appearance_mode("dark")

_ICOANE = {}


def _hex(culoare, alfa=255):
    return (int(culoare[1:3], 16), int(culoare[3:5], 16), int(culoare[5:7], 16), alfa)


def pat_icon(stare):
    """Pat vazut din lateral. stare: 'liber' | 'ocupat' | None.
    Pat ocupat = stick man culcat, acoperit cu patura."""
    if stare in _ICOANE:
        return _ICOANE[stare]

    S, W, H = 6, 56, 34
    col = {"liber": FREE, "ocupat": BUSY, None: NA}[stare]
    c, moale = _hex(col), _hex(col, 90)

    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def rect(x0, y0, x1, y1, raza=1.5, **k):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=raza * S, **k)

    rect(2, 5, 4.5, 31, 1, fill=c)                                            # tablie
    rect(51, 15, 53.5, 31, 1, fill=c)                                         # picior pat
    rect(4.5, 21, 51, 26.5, 1.5, fill=moale, outline=c, width=int(1.4 * S))   # saltea
    rect(7, 18, 19.5, 21.5, 2, fill=moale, outline=c, width=int(1.2 * S))     # perna

    if stare == "ocupat":
        d.ellipse([9.5 * S, 11 * S, 17.5 * S, 19 * S], outline=c, width=int(2.3 * S))  # cap
        rect(18, 14.5, 50, 23.5, 3.5, fill=_hex(col, 170), outline=c, width=int(1.6 * S))  # patura
        d.line([(22.5 * S, 15.3 * S), (22.5 * S, 22.7 * S)], fill=_hex(BG), width=int(1.4 * S))
        d.line([(28 * S, 19 * S), (46 * S, 19 * S)], fill=_hex(BG, 140), width=int(1.0 * S))

    im = im.resize((W * 2, H * 2), Image.LANCZOS)
    _ICOANE[stare] = ctk.CTkImage(light_image=im, dark_image=im, size=(46, 28))
    return _ICOANE[stare]


def nivel(procent):
    """Returneaza (text, culoare fundal, culoare text) pentru gradul de ocupare."""
    if procent >= 100:
        return "Complet ocupat", BUSY_D, BUSY
    if procent >= 75:
        return "Aproape ocupat", WARN_D, WARN
    return "Disponibil", FREE_D, FREE


def deseneaza_inel(cv, procent, culoare, size=110, grosime=11, sub="ocupat"):
    cv.delete("all")
    a = grosime / 2 + 2
    cv.create_oval(a, a, size - a, size - a, outline=LINE, width=grosime)
    if procent is not None and procent > 0:
        cv.create_arc(a, a, size - a, size - a, start=90, extent=-min(359.9, 3.6 * procent),
                      style="arc", outline=culoare, width=grosime)
    cv.create_text(size / 2, size / 2 - 6, text="–" if procent is None else f"{procent:.0f}%",
                   fill=INK, font=(F, 18, "bold"))
    cv.create_text(size / 2, size / 2 + 15, text=sub, fill=MUTED, font=(F, 10))


def antet(fereastra, subtitlu):
    """Creeaza antetul ferestrei; returneaza eticheta de stare a conexiunii."""
    h = ctk.CTkFrame(fereastra, fg_color=CARD, corner_radius=0, height=66)
    h.grid(row=0, column=0, columnspan=3, sticky="ew")
    h.pack_propagate(False)
    ctk.CTkLabel(h, text="＋", width=38, height=38, corner_radius=10, fg_color=ACCENT,
                 text_color=BG, font=(F, 22, "bold")).pack(side="left", padx=(20, 12), pady=14)
    t = ctk.CTkFrame(h, fg_color="transparent")
    t.pack(side="left")
    ctk.CTkLabel(t, text="Spital IoT", font=(F, 18, "bold"), text_color=INK).pack(anchor="w")
    ctk.CTkLabel(t, text=subtitlu, font=(F, 12), text_color=MUTED).pack(anchor="w")
    conexiune = ctk.CTkLabel(h, text="● Se conecteaza...", font=(F, 12), text_color=MUTED)
    conexiune.pack(side="right", padx=22)
    return conexiune


def seteaza_conexiune(eticheta, conectat):
    eticheta.configure(text="● Conectat" if conectat else "● Deconectat",
                       text_color=FREE if conectat else BUSY)


def pregateste_grila(fereastra):
    fereastra.configure(fg_color=BG)
    for c in range(3):
        fereastra.grid_columnconfigure(c, weight=1, uniform="c")
    fereastra.grid_rowconfigure(1, weight=1, uniform="r")
    fereastra.grid_rowconfigure(2, weight=1, uniform="r")


def pozitie(i):
    """Pozitia (rand, coloana) a cardului cu indexul i (pornind de la 0)."""
    return 1 + i // 3, i % 3


def card_salon(parinte, i, numar_paturi, comanda=None, variabila=None):
    """Card pentru un salon. i pornește de la 0.
    comanda(i, j) - apelata la apasarea unui pat (doar Publisher).
    variabila - BooleanVar pentru comutatorul de selectare (doar Publisher)."""
    card = ctk.CTkFrame(parinte, fg_color=CARD, corner_radius=18, border_width=1, border_color=LINE)
    r, c = pozitie(i)
    card.grid(row=r, column=c, sticky="nsew", padx=10, pady=10)

    sus = ctk.CTkFrame(card, fg_color="transparent")
    sus.pack(fill="x", padx=16, pady=(14, 0))
    ctk.CTkLabel(sus, text=f"Salonul {i + 1}", font=(F, 15, "bold"), text_color=INK).pack(side="left")
    insigna = ctk.CTkLabel(sus, text="Date indisponibile", corner_radius=10, height=22, padx=10,
                           font=(F, 11, "bold"), fg_color=CARD2, text_color=MUTED)
    insigna.pack(side="right")
    if variabila is not None:
        ctk.CTkSwitch(sus, text="", variable=variabila, width=40, progress_color=ACCENT,
                      button_color=INK).pack(side="right", padx=(0, 10))

    mijloc = ctk.CTkFrame(card, fg_color="transparent")
    mijloc.pack(fill="both", expand=True, padx=14, pady=(8, 14))
    inel = tk.Canvas(mijloc, width=110, height=110, bg=CARD, highlightthickness=0)
    inel.pack(side="left", padx=(2, 10))

    grila = ctk.CTkFrame(mijloc, fg_color="transparent")
    grila.pack(side="left", expand=True, fill="both")
    paturi = []
    for j in range(numar_paturi):
        b = ctk.CTkButton(grila, text="", image=pat_icon(None), compound="top", width=62, height=78,
                          corner_radius=12, border_width=2, hover=False, font=(F, 11, "bold"),
                          command=(lambda j=j: comanda(i, j)) if comanda else None)
        b.grid(row=j // 2, column=j % 2, padx=2, pady=4)
        paturi.append(b)

    salon = dict(card=card, insigna=insigna, inel=inel, paturi=paturi)
    deseneaza_salon(salon, None)
    return salon


def deseneaza_salon(salon, paturi):
    """paturi: lista de 0/1 sau None (date indisponibile)."""
    if paturi is None:
        deseneaza_inel(salon["inel"], None, NA)
        salon["insigna"].configure(text="Date indisponibile", fg_color=CARD2, text_color=MUTED)
        for j, b in enumerate(salon["paturi"]):
            b.configure(text=f"Pat {j + 1}\n–", image=pat_icon(None),
                        fg_color=CARD2, border_color=LINE, text_color=NA)
        return

    procent = sum(paturi) * 100 / len(paturi)
    text, fundal, culoare = nivel(procent)
    deseneaza_inel(salon["inel"], procent, culoare)
    salon["insigna"].configure(text=text, fg_color=fundal, text_color=culoare)
    for j, b in enumerate(salon["paturi"]):
        ocupat = paturi[j] == 1
        b.configure(text=f"Pat {j + 1}\n" + ("Ocupat" if ocupat else "Liber"),
                    image=pat_icon("ocupat" if ocupat else "liber"),
                    fg_color=BUSY_D if ocupat else FREE_D,
                    border_color=BUSY if ocupat else FREE,
                    text_color=BUSY if ocupat else FREE)
