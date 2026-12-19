import sqlite3
from datetime import datetime
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner

db = sqlite3.connect("gestion.db")
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS produits (id INTEGER PRIMARY KEY, nom TEXT, prix REAL)")
cur.execute("CREATE TABLE IF NOT EXISTS commandes (id INTEGER PRIMARY KEY, client TEXT, produit TEXT, quantite INTEGER, total REAL, date TEXT)")
db.commit()

if cur.execute("SELECT COUNT(*) FROM produits").fetchone()[0] == 0:
    for nom, prix in [("Chambre 5$", 5), ("Chambre 10$", 10), ("Chambre 15$", 15)]:
        cur.execute("INSERT INTO produits (nom, prix) VALUES (?, ?)", (nom, prix))
    db.commit()

class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=20, spacing=15)
        box.add_widget(Label(text="GESTION HOTEL", font_size=28, bold=True))
        for texte, ecran in [("Produits", "produits"), ("Nouvelle commande", "commande"), ("Historique", "historique")]:
            b = Button(text=texte, size_hint_y=None, height=55)
            b.bind(on_press=lambda x, e=ecran: setattr(self.manager, "current", e))
            box.add_widget(b)
        self.add_widget(box)

class ProduitsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.box = BoxLayout(orientation="vertical", padding=15, spacing=10)
        self.liste = Label(text="", halign="left", valign="top")
        self.nom = TextInput(hint_text="Nom du produit", size_hint_y=None, height=45)
        self.prix = TextInput(hint_text="Prix en $", input_filter="float", size_hint_y=None, height=45)
        self.msg = Label(text="")
        b1 = Button(text="Ajouter produit", size_hint_y=None, height=50)
        b1.bind(on_press=self.ajouter)
        b2 = Button(text="Retour menu", size_hint_y=None, height=50)
        b2.bind(on_press=lambda x: setattr(self.manager, "current", "menu"))
        self.box.add_widget(self.liste)
        self.box.add_widget(self.nom)
        self.box.add_widget(self.prix)
        self.box.add_widget(b1)
        self.box.add_widget(self.msg)
        self.box.add_widget(b2)
        self.add_widget(self.box)
        self.refresh()
    def refresh(self):
        lignes = cur.execute("SELECT nom, prix FROM produits").fetchall()
        self.liste.text = "\n".join([f"- {n} : {p} $" for n, p in lignes]) or "Aucun produit"
    def ajouter(self, x):
        if self.nom.text and self.prix.text:
            cur.execute("INSERT INTO produits (nom, prix) VALUES (?, ?)", (self.nom.text, float(self.prix.text)))
            db.commit()
            self.msg.text = "Produit ajouté"
            self.nom.text = ""
            self.prix.text = ""
            self.refresh()

class CommandeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=15, spacing=10)
        self.client = TextInput(hint_text="Nom du client", size_hint_y=None, height=45)
        self.spinner = Spinner(text="Choisir produit", size_hint_y=None, height=45)
        self.quantite = TextInput(hint_text="Duree / Quantite ex: 5", input_filter="int", size_hint_y=None, height=45)
        self.total_label = Label(text="Total : 0 $", font_size=20, bold=True)
        self.msg = Label(text="")
        b1 = Button(text="Calculer total", size_hint_y=None, height=50)
        b1.bind(on_press=self.calculer)
        b2 = Button(text="Valider commande / Ticket", size_hint_y=None, height=50)
        b2.bind(on_press=self.valider)
        b3 = Button(text="Retour menu", size_hint_y=None, height=50)
        b3.bind(on_press=lambda x: setattr(self.manager, "current", "menu"))
        box.add_widget(self.client)
        box.add_widget(self.spinner)
        box.add_widget(self.quantite)
        box.add_widget(self.total_label)
        box.add_widget(b1)
        box.add_widget(b2)
        box.add_widget(self.msg)
        box.add_widget(b3)
        self.add_widget(box)
        self.refresh_produits()
    def refresh_produits(self):
        produits = cur.execute("SELECT nom FROM produits").fetchall()
        self.spinner.values = [p[0] for p in produits]
    def get_prix(self):
        r = cur.execute("SELECT prix FROM produits WHERE nom=?", (self.spinner.text,)).fetchone()
        return r[0] if r else 0
    def calculer(self, x):
        try:
            total = self.get_prix() * int(self.quantite.text)
            self.total_label.text = f"Total : {total} $"
        except:
            self.msg.text = "Verifie produit et quantite"
    def valider(self, x):
        try:
            total = self.get_prix() * int(self.quantite.text)
            date_jour = datetime.now().strftime("%d/%m/%Y %H:%M")
            cur.execute("INSERT INTO commandes (client, produit, quantite, total, date) VALUES (?, ?, ?, ?, ?)",
                        (self.client.text, self.spinner.text, int(self.quantite.text), total, date_jour))
            db.commit()
            ticket = self.manager.get_screen("ticket")
            ticket.set_ticket(self.client.text, self.spinner.text, self.quantite.text, total, date_jour)
            self.manager.current = "ticket"
        except:
            self.msg.text = "Remplis tout avant de valider"

class TicketScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.box = BoxLayout(orientation="vertical", padding=20, spacing=10)
        self.texte = Label(text="", halign="left", valign="top")
        b = Button(text="Retour menu", size_hint_y=None, height=50)
        b.bind(on_press=lambda x: setattr(self.manager, "current", "menu"))
        self.box.add_widget(self.texte)
        self.box.add_widget(b)
        self.add_widget(self.box)
    def set_ticket(self, client, produit, quantite, total, date_jour):
        self.texte.text = (
            f"=== MON HOTEL ===\nContact : a completer\n\n"
            f"TICKET DE VALIDATION\n"
            f"Client : {client}\n"
            f"Produit : {produit}\n"
            f"Duree / Quantite : {quantite}\n"
            f"Total a payer : {total} $\n"
            f"Date : {date_jour}\n\nMerci et bon sejour !"
        )

class HistoriqueScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=15, spacing=10)
        self.liste = Label(text="")
        b = Button(text="Retour menu", size_hint_y=None, height=50)
        b.bind(on_press=lambda x: setattr(self.manager, "current", "menu"))
        box.add_widget(self.liste)
        box.add_widget(b)
        self.add_widget(box)
    def on_enter(self):
        lignes = cur.execute("SELECT client, produit, quantite, total, date FROM commandes ORDER BY id DESC").fetchall()
        self.liste.text = "\n".join([f"{d} | {c} | {p} x{q} = {t} $" for c, p, q, t, d in lignes]) or "Aucune commande"

class GestionApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name="menu"))
        sm.add_widget(ProduitsScreen(name="produits"))
        sm.add_widget(CommandeScreen(name="commande"))
        sm.add_widget(TicketScreen(name="ticket"))
        sm.add_widget(HistoriqueScreen(name="historique"))
        return sm

GestionApp().run()
