import sqlite3, hashlib, os, math
from datetime import datetime
from flask import Flask, request, redirect, session, send_file, jsonify
app = Flask(__name__)
app.secret_key = "gergovie-secret"
os.makedirs("static", exist_ok=True)
db = sqlite3.connect("gestion.db", check_same_thread=False)
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS produits (id INTEGER PRIMARY KEY, nom TEXT, prix REAL, categorie TEXT DEFAULT 'Standard')")
cur.execute("CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY, nom TEXT UNIQUE)")
cur.execute("CREATE TABLE IF NOT EXISTS commandes (id INTEGER PRIMARY KEY, client TEXT, produit TEXT, quantite REAL, total REAL, date TEXT, homme_nom TEXT DEFAULT '', femme_nom TEXT DEFAULT '', homme_adr TEXT DEFAULT '', femme_adr TEXT DEFAULT '', entree TEXT DEFAULT '', sortie TEXT DEFAULT '', mode TEXT DEFAULT 'Jours', duree_txt TEXT DEFAULT '')")
cur.execute("CREATE TABLE IF NOT EXISTS infos (id INTEGER PRIMARY KEY, hotel TEXT, contact TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS admin (id INTEGER PRIMARY KEY, code_hash TEXT)")
db.commit()
for col in ["homme_nom","femme_nom","homme_adr","femme_adr","entree","sortie","mode","chambre","duree_txt"]:
    try: cur.execute(f"ALTER TABLE commandes ADD COLUMN {col} TEXT DEFAULT ''"); db.commit()
    except: pass
try: cur.execute("ALTER TABLE commandes ADD COLUMN quantite REAL"); db.commit()
except: pass
if cur.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
    for c in ["Standard", "VIP", "Suite"]:
        cur.execute("INSERT OR IGNORE INTO categories (nom) VALUES (?)", (c,))
    db.commit()
if cur.execute("SELECT COUNT(*) FROM admin").fetchone()[0] == 0:
    h = hashlib.sha256("1234".encode()).hexdigest()
    cur.execute("INSERT INTO admin (code_hash) VALUES (?)", (h,)); db.commit()
STYLE = """
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#0a7a42">
<style>
body{font-family:sans-serif;margin:0;background:#f2f2f2}
.box{max-width:520px;margin:auto;padding:15px}
.card{background:white;padding:15px;border-radius:12px;margin-bottom:12px}
input,select{width:100%;padding:12px;margin:6px 0;border:1px solid #ccc;border-radius:8px;font-size:16px;box-sizing:border-box}
button,.btn{display:block;width:100%;padding:13px;margin:8px 0;background:#0a7a42;color:white;border:none;border-radius:10px;font-size:17px;text-align:center;text-decoration:none}
.btn2{background:#333}.btnred{background:#b00020}
.ticket{border:2px dashed #333;padding:15px;background:white}
.badge{background:#eee;padding:3px 8px;border-radius:20px;font-size:13px}
.logo{max-width:120px;display:block;margin:auto}
label{font-weight:bold;font-size:14px}
</style>
"""
def is_admin(): return session.get("admin") == True
def header(t): return STYLE + f'<div class="box"><h2 style="text-align:center">{t}</h2>'
def logo_html():
    if os.path.exists("static/logo.png"): return '<img class="logo" src="/static/logo.png">'
    return ""
@app.route("/manifest.json")
def manifest():
    h = cur.execute("SELECT hotel FROM infos WHERE id=1").fetchone()[0]
    return jsonify({"name": h, "short_name": h, "start_url": "/", "display": "standalone", "background_color": "#ffffff", "theme_color": "#0a7a42", "icons": [{"src": "/static/logo.png", "sizes": "512x512", "type": "image/png"}]})
@app.route("/static/logo.png")
def logo_file():
    if os.path.exists("static/logo.png"): return send_file("static/logo.png", mimetype="image/png")
    return "Pas de logo", 404
@app.route("/")
def menu():
    return STYLE + """<div class="box"><h1 style="text-align:center">GESTION HOTEL</h1>
    <div class="card"><a class="btn" href="/commande">Nouvelle commande</a>
    <a class="btn" href="/produits">Voir produits / prix</a>
    <a class="btn" href="/historique">Historique</a>
    <a class="btn btn2" href="/admin">Espace Patron (Admin)</a></div>
    <p style="text-align:center">Astuce : dans Chrome, Menu > Ajouter a l'ecran d'accueil, pour l'installer comme une appli.</p></div>"""
@app.route("/produits")
def produits():
    lignes = cur.execute("SELECT nom, prix, categorie FROM produits ORDER BY categorie, prix").fetchall()
    liste = "".join([f"<p><b>{n}</b> <span class='badge'>{c}</span> : {p} $ / unite</p>" for n, p, c in lignes])
    return header("Produits - Lecture seule") + f'<div class="card">{liste or "Aucun produit"}</div><a class="btn btn2" href="/">Retour</a></div>'
@app.route("/commande", methods=["GET", "POST"])
def commande():
    produits = cur.execute("SELECT nom, prix, categorie FROM produits").fetchall()
    options = "".join([f'<option value="{n}">{c} - {n} - {p} $ / unite</option>' for n, p, c in produits])
    if request.method == "POST":
        homme = request.form.get("homme_nom", "")
        femme = request.form.get("femme_nom", "")
        homme_adr = request.form.get("homme_adr", "")
        femme_adr = request.form.get("femme_adr", "")
        produit = request.form["produit"]; mode = "Jours"; chambre = request.form.get("chambre", "")
        entree_s = request.form["entree"]; sortie_s = request.form["sortie"]
        entree = datetime.fromisoformat(entree_s); sortie = datetime.fromisoformat(sortie_s)
        secs = (sortie - entree).total_seconds()
        if secs <= 0: return header("Erreur") + '<div class="card"><p>La sortie doit etre apres l entree.</p></div><a class="btn btn2" href="/commande">Retour</a></div>'
        duree = math.ceil(secs / 86400); duree_txt = f"{duree} jour(s)"
        prix = cur.execute("SELECT prix FROM produits WHERE nom=?", (produit,)).fetchone()[0]
        total = prix * duree
        date_jour = datetime.now().strftime("%d/%m/%Y %H:%M")
        client = (homme + " / " + femme).strip(" / ")
        cur.execute("INSERT INTO commandes (client, produit, quantite, total, date, homme_nom, femme_nom, homme_adr, femme_adr, entree, sortie, mode, chambre, duree_txt) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (client, produit, duree, total, date_jour, homme, femme, homme_adr, femme_adr, entree_s, sortie_s, mode, chambre, duree_txt))
        db.commit(); return redirect(f"/ticket/{cur.lastrowid}")
    return header("Nouvelle commande") + f"""<div class="card"><form method="post">
    <label>Nom Homme</label><input name="homme_nom" placeholder="Nom de l'homme">
    <label>Adresse Homme</label><input name="homme_adr" placeholder="Adresse de l'homme">
    <label>Nom Femme</label><input name="femme_nom" placeholder="Nom de la femme">
    <label>Adresse Femme</label><input name="femme_adr" placeholder="Adresse de la femme">
    <label>Produit</label><select name="produit">{options}</select>
    <label>Numero de la chambre</label><input name="chambre" placeholder="Ex: Chambre 12" required>
    <label>Date + heure d'entree</label><input name="entree" type="datetime-local" required>
    <label>Date + heure de sortie</label><input name="sortie" type="datetime-local" required>
    <p>La duree et le total se calculent tout seuls.</p>
    <button>Valider commande / Ticket</button></form></div>
    <a class="btn btn2" href="/">Retour</a></div>"""
@app.route("/ticket/<int:cid>")
def ticket(cid):
    h, contact = cur.execute("SELECT hotel, contact FROM infos WHERE id=1").fetchone()
    r = cur.execute("SELECT client, produit, quantite, total, date, homme_nom, femme_nom, homme_adr, femme_adr, entree, sortie, mode, chambre, duree_txt FROM commandes WHERE id=?", (cid,)).fetchone()
    client, produit, qte, total, date_jour, homme, femme, homme_adr, femme_adr, entree, sortie, mode, chambre, duree_txt = r
    return STYLE + f"""<div class="box"><div class="ticket">
    {logo_html()}
    <h2 style="text-align:center">{h}</h2><p style="text-align:center">{contact}</p><hr>
    <h2 style="text-align:center">TICKET DE VALIDATION</h2>
    <p><b>Homme :</b> {homme or "-"}</p><p><b>Adresse homme :</b> {homme_adr or "-"}</p>
    <p><b>Femme :</b> {femme or "-"}</p><p><b>Adresse femme :</b> {femme_adr or "-"}</p>
    <p><b>Produit :</b> {produit}</p><p><b>Chambre :</b> {chambre or "-"}</p>
    <p><b>Entree :</b> {entree}</p><p><b>Sortie :</b> {sortie}</p>
    <p><b>Duree :</b> {duree_txt}</p>
    <p><b>Total a payer :</b> {total} $</p>
    <p><b>Date du ticket :</b> {date_jour}</p><hr><p style="text-align:center">Merci et bon sejour !</p></div>
    <a class="btn" href="/">Retour menu</a><button onclick="window.print()">Imprimer / PDF</button></div>"""
@app.route("/historique")
def historique():
    lignes = cur.execute("SELECT client, produit, quantite, total, date, duree_txt FROM commandes ORDER BY id DESC").fetchall()
    liste = "".join([f"<p>{d} | {c} | {p} - {du} = {t} $</p>" for c, p, q, t, d, du in lignes])
    return header("Historique") + f'<div class="card">{liste or "Aucune commande"}</div><a class="btn btn2" href="/">Retour</a></div>'
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not is_admin():
        if request.method == "POST":
            h = hashlib.sha256(request.form["code"].encode()).hexdigest()
            if cur.execute("SELECT COUNT(*) FROM admin WHERE code_hash=?", (h,)).fetchone()[0] > 0:
                session["admin"] = True; return redirect("/admin")
            return header("Erreur") + '<div class="card"><p>Code faux.</p></div><a class="btn btn2" href="/admin">Reessayer</a></div>'
        return header("Espace Patron") + '<div class="card"><form method="post"><input name="code" type="password" placeholder="Code patron"><button>Entrer</button></form></div><a class="btn btn2" href="/">Retour</a></div>'
    cats = cur.execute("SELECT nom FROM categories").fetchall()
    cat_opts = "".join([f'<option>{c[0]}</option>' for c in cats])
    prods = cur.execute("SELECT id, nom, prix, categorie FROM produits").fetchall()
    prod_list = "".join([f"<p>{n} - {p} $ ({c}) <a href='/supprimer_produit/{i}'>Supprimer</a></p>" for i, n, p, c in prods])
    return header("Espace Patron") + f"""<div class="card"><h3>Logo de l'hotel</h3>
    <form method="post" action="/upload_logo" enctype="multipart/form-data"><input type="file" name="logo" accept="image/*"><button>Mettre le logo sur le ticket</button></form></div>
    <div class="card"><h3>Nom hotel / Contact</h3><form method="post" action="/infos"><input name="hotel" placeholder="Nom de l'hotel"><input name="contact" placeholder="Contact / adresse"><button>Enregistrer</button></form></div>
    <div class="card"><h3>Ajouter produit</h3><form method="post" action="/ajout_produit"><input name="nom" placeholder="Nom produit" required><input name="prix" type="number" step="0.01" placeholder="Prix par jour ou par heure" required><select name="categorie">{cat_opts}</select><button>Ajouter</button></form>{prod_list}</div>
    <div class="card"><h3>Ajouter categorie</h3><form method="post" action="/ajout_categorie"><input name="nom" placeholder="Ex: Suite"><button>Ajouter categorie</button></form></div>
    <div class="card"><h3>Changer code patron</h3><form method="post" action="/changer_code"><input name="nouveau" type="password" placeholder="Nouveau code"><button>Changer</button></form></div>
    <a class="btn btnred" href="/logout">Se deconnecter</a><a class="btn btn2" href="/">Retour menu</a></div>"""
@app.route("/upload_logo", methods=["POST"])
def upload_logo():
    if not is_admin(): return redirect("/admin")
    f = request.files.get("logo")
    if f: f.save("static/logo.png")
    return redirect("/admin")
@app.route("/infos", methods=["POST"])
def infos():
    if not is_admin(): return redirect("/admin")
    if cur.execute("SELECT COUNT(*) FROM infos").fetchone()[0] == 0: cur.execute("INSERT INTO infos (id, hotel, contact) VALUES (1, ?, ?)", (request.form["hotel"], request.form["contact"]))
    else: cur.execute("UPDATE infos SET hotel=?, contact=? WHERE id=1", (request.form["hotel"], request.form["contact"]))
    db.commit(); return redirect("/admin")
@app.route("/ajout_produit", methods=["POST"])
def ajout_produit():
    if not is_admin(): return redirect("/admin")
    cur.execute("INSERT INTO produits (nom, prix, categorie) VALUES (?, ?, ?)", (request.form["nom"], float(request.form["prix"]), request.form["categorie"])); db.commit(); return redirect("/admin")
@app.route("/ajout_categorie", methods=["POST"])
def ajout_categorie():
    if not is_admin(): return redirect("/admin")
    cur.execute("INSERT OR IGNORE INTO categories (nom) VALUES (?)", (request.form["nom"],)); db.commit(); return redirect("/admin")
@app.route("/changer_code", methods=["POST"])
def changer_code():
    if not is_admin(): return redirect("/admin")
    h = hashlib.sha256(request.form["nouveau"].encode()).hexdigest()
    cur.execute("UPDATE admin SET code_hash=? WHERE id=1", (h,)); db.commit(); return redirect("/admin")
@app.route("/supprimer_produit/<int:pid>")
def supprimer_produit(pid):
    if not is_admin(): return redirect("/admin")
    cur.execute("DELETE FROM produits WHERE id=?", (pid,)); db.commit(); return redirect("/admin")
@app.route("/logout")
def logout():
    session.clear(); return redirect("/")
if cur.execute("SELECT COUNT(*) FROM infos").fetchone()[0] == 0:
    cur.execute("INSERT INTO infos (id, hotel, contact) VALUES (1, 'MON HOTEL', 'Contact')"); db.commit()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
