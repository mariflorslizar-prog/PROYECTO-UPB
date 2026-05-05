from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import pandas as pd

app = Flask(__name__)
app.secret_key = "clave_segura"

USER = "admin"
PASS = "1234"

def crear_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # TABLA ESTUDIANTES
    c.execute("""
    CREATE TABLE IF NOT EXISTS estudiantes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        colegio TEXT,
        apellido_paterno TEXT,
        apellido_materno TEXT,
        nombres TEXT,
        celular TEXT,
        hermano TEXT,
        nombre_padre TEXT,
        apellido_padre TEXT,
        relacion TEXT,
        celular_padre TEXT,
        carreras TEXT
    )
    """)

    # TABLA COLEGIOS
    c.execute("""
    CREATE TABLE IF NOT EXISTS colegios (
        nombre TEXT,
        link TEXT
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS config (
    id INTEGER PRIMARY KEY,
    link_general TEXT
    )
    """)

    c.execute("SELECT COUNT(*) FROM config")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO config VALUES (1, '')")

    # INSERTAR COLEGIOS SOLO UNA VEZ
    c.execute("SELECT COUNT(*) FROM colegios")
    total = c.fetchone()[0]

    if total == 0:
        colegios = [
            ("AISB", ""),
            ("La Salle", ""),
            ("Don Bosco", ""),
            ("San Agustín", ""),
            ("Calvert", ""),
            ("Instituto Americano", ""),
            ("German School Federico Froebel", ""),
            ("Tiquipaya", ""),
            ("Loyola", ""),
            ("Santa Ana", ""),
            ("Santo Domingo Savio A (SADOSA)", ""),
            ("Santo Domingo Savio B (SADOSA)", ""),
            ("Pedro Poveda", ""),
            ("Cala-Cala", ""),
            ("Maryknoll", ""),
            ("Italo Boliviano", ""),
            ("Isaac Attie", ""),
            ("Hughes Schools", ""),
            ("Urkupiña", ""),
            ("Otro", "")
        ]
        c.executemany("INSERT INTO colegios VALUES (?, ?)", colegios)

    conn.commit()
    conn.close()

crear_db()

# HOME
@app.route("/")
def home():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT nombre FROM colegios ORDER BY nombre ASC")
    colegios = c.fetchall()

    conn.close()

    return render_template("index.html", colegios=colegios)

# REGISTRO
@app.route("/registro", methods=["POST"])
def registro():

    colegio = request.form["colegio"]
    carreras = request.form.getlist("carrera")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # GUARDAR ESTUDIANTE
    c.execute("""
    INSERT INTO estudiantes (
        colegio, apellido_paterno, apellido_materno, nombres, celular,
        hermano, nombre_padre, apellido_padre, relacion, celular_padre, carreras
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        colegio,
        request.form["apellido_paterno"],
        request.form["apellido_materno"],
        request.form["nombres"],
        request.form["celular"],
        request.form["hermano"],
        request.form["nombre_padre"],
        request.form["apellido_padre"],
        request.form["relacion"],
        request.form["celular_padre"],
        ", ".join(carreras)
    ))

    # LINK POR COLEGIO
    c.execute("SELECT link FROM colegios WHERE nombre=?", (colegio,))
    colegio_link = c.fetchone()

    # LINK GENERAL
    c.execute("SELECT link_general FROM config WHERE id=1")
    general_row = c.fetchone()
    general_link = general_row[0] if general_row else None

    conn.commit()
    conn.close()

    # REGLA FINAL
    if colegio == "Otro":
        link = general_link
    else:
        link = colegio_link[0] if colegio_link and colegio_link[0] else general_link

    return render_template(
        "exito.html",
        nombre=request.form["nombres"],
        link=link
    )
    
# LOGIN
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["user"] == USER and request.form["pass"] == PASS:
            session["admin"] = True
            return redirect("/admin")
    return render_template("login.html")

# ADMIN
@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM estudiantes")
    estudiantes = c.fetchall()

    conn.close()

    return render_template("admin.html", estudiantes=estudiantes)

@app.route("/admin_links", methods=["GET", "POST"])
def admin_links():
    if not session.get("admin"):
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":

        # LINK GENERAL
        general = request.form["general"]
        c.execute("UPDATE config SET link_general=? WHERE id=1", (general,))

        # LINKS POR COLEGIO
        for key in request.form:
            if key.startswith("col_"):
                nombre = key.replace("col_", "")
                c.execute("UPDATE colegios SET link=? WHERE nombre=?", 
                          (request.form[key], nombre))

        conn.commit()

    c.execute("SELECT nombre, link FROM colegios")
    colegios = c.fetchall()

    c.execute("SELECT link_general FROM config WHERE id=1")
    general = c.fetchone()[0]

    conn.close()

    return render_template("admin_links.html", colegios=colegios, general=general)

# EXPORTAR
@app.route("/exportar")
def exportar():
    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query("SELECT * FROM estudiantes", conn)
    conn.close()

    import io
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Estudiantes")

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="estudiantes.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

if __name__ == "__main__":
    app.run(debug=True)