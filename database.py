import sqlite3

DATABASE_NAME = 'labtech.db'

def conectar_db():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_db():
    with conectar_db() as db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL,
                tipo TEXT CHECK(tipo IN ('admin', 'user')) NOT NULL
            )''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS laboratorios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                capacidade INTEGER DEFAULT 0
            )''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS turmas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT UNIQUE NOT NULL
            )''')
        
        db.execute('''
            CREATE TABLE IF NOT EXISTS reservas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_id INTEGER NOT NULL,
                turma_id INTEGER NOT NULL,
                usuario_id INTEGER NOT NULL,
                data TEXT NOT NULL,
                FOREIGN KEY(lab_id) REFERENCES laboratorios(id) ON DELETE CASCADE,
                FOREIGN KEY(turma_id) REFERENCES turmas(id) ON DELETE CASCADE,
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                UNIQUE(lab_id, data) -- Regra de ouro: impede duplicidade no mesmo lab/data
            )''')

        try:
            db.execute("INSERT INTO usuarios (usuario, senha, tipo) VALUES (?, ?, ?)", 
                       ('admin', '1234', 'admin'))
            db.commit()
        except sqlite3.IntegrityError:
            pass

if __name__ == "__main__":
    inicializar_db()