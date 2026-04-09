from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
from datetime import datetime
from functools import wraps
from database import conectar_db, inicializar_db 

app = Flask(__name__)
app.secret_key = '1985791' 

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session or session.get('usuario_tipo') != 'admin':
            return redirect(url_for('dashboard_usuario'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'usuario_id' in session:
        return redirect(url_for('dashboard_admin' if session.get('usuario_tipo') == 'admin' else 'dashboard_usuario'))
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    dados = request.json
    usuario = dados.get('usuario')
    senha = dados.get('senha')
    
    with conectar_db() as db:
        user = db.execute('SELECT * FROM usuarios WHERE usuario = ? AND senha = ?', (usuario, senha)).fetchone()
    
    if user:
        session['usuario_id'] = user['id']
        session['usuario_nome'] = user['usuario']
        session['usuario_tipo'] = user['tipo']
        return jsonify({"status": "sucesso", "tipo": user['tipo']}), 200
        
    return jsonify({"status": "erro", "mensagem": "Usuário ou senha incorretos"}), 401

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard_admin')
@admin_required
def dashboard_admin():
    with conectar_db() as db:
        labs = db.execute('SELECT * FROM laboratorios').fetchall()
        total_turmas = db.execute('SELECT COUNT(*) FROM turmas').fetchone()[0]
        total_profs = db.execute("SELECT COUNT(*) FROM usuarios WHERE tipo = 'user'").fetchone()[0]
    
    return render_template('admin.html', 
                           laboratorios=labs, 
                           total_turmas=total_turmas, 
                           total_profs=total_profs, 
                           nome_usuario=session.get('usuario_nome'))

@app.route('/dashboard_usuario')
@login_required
def dashboard_usuario():
    with conectar_db() as db:
        labs = db.execute('SELECT * FROM laboratorios').fetchall()
    return render_template('user.html', laboratorios=labs, nome_usuario=session.get('usuario_nome'))

@app.route('/gerenciar_laboratorios', methods=['GET', 'POST'])
@admin_required
def gerenciar_laboratorios():
    with conectar_db() as db:
        if request.method == 'POST':
            nome = request.form.get('nome')
            capacidade = request.form.get('capacidade')
            db.execute('INSERT INTO laboratorios (nome, capacidade) VALUES (?, ?)', (nome, capacidade))
            db.commit()
            return redirect(url_for('gerenciar_laboratorios'))

        labs = db.execute('SELECT * FROM laboratorios').fetchall()
    return render_template('gerenciar_labs.html', laboratorios=labs, nome_usuario=session.get('usuario_nome'))

@app.route('/excluir_laboratorio/<int:id>')
@admin_required
def excluir_laboratorio(id):
    with conectar_db() as db:
        db.execute('DELETE FROM laboratorios WHERE id = ?', (id,))
        db.commit()
    return redirect(url_for('gerenciar_laboratorios'))

@app.route('/gerenciar_professores', methods=['GET', 'POST'])
@admin_required
def gerenciar_professores():
    with conectar_db() as db:
        if request.method == 'POST':
            usuario = request.form.get('usuario')
            senha = request.form.get('senha')
            try:
                db.execute('INSERT INTO usuarios (usuario, senha, tipo) VALUES (?, ?, ?)', (usuario, senha, 'user'))
                db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
            return redirect(url_for('gerenciar_professores'))

        professores = db.execute("SELECT * FROM usuarios WHERE tipo = 'user'").fetchall()
    return render_template('gerenciar_professores.html', professores=professores, nome_usuario=session.get('usuario_nome'))

@app.route('/get_reservas/<int:lab_id>')
@login_required
def get_reservas(lab_id):
    query = '''
        SELECT r.data, u.usuario as professor, t.nome as turma
        FROM reservas r
        JOIN usuarios u ON r.usuario_id = u.id
        JOIN turmas t ON r.turma_id = t.id
        WHERE r.lab_id = ?
    '''
    with conectar_db() as db:
        reservas = db.execute(query, (lab_id,)).fetchall()
    return jsonify([dict(r) for r in reservas])

@app.route('/reservar', methods=['POST'])
@login_required
def reservar():
    dados = request.json
    lab_id, turma_id, data = dados.get('lab_id'), dados.get('turma_id'), dados.get('data')

    if not all([lab_id, turma_id, data]):
        return jsonify({"status": "erro", "mensagem": "Dados incompletos!"}), 400

    with conectar_db() as db:
        try:
            ocupado = db.execute('SELECT id FROM reservas WHERE lab_id = ? AND data = ?', (lab_id, data)).fetchone()
            if ocupado:
                return jsonify({"status": "erro", "mensagem": "Laboratório já reservado!"}), 400

            db.execute('INSERT INTO reservas (lab_id, turma_id, data, usuario_id) VALUES (?, ?, ?, ?)', 
                       (lab_id, turma_id, data, session['usuario_id']))
            db.commit()
            return jsonify({"status": "sucesso"}), 200
        except Exception as e:
            return jsonify({"status": "erro", "mensagem": "Erro interno no servidor"}), 500

@app.route('/gerenciar_turmas', methods=['GET', 'POST'])
def gerenciar_turmas():
    if 'usuario_id' not in session:
        return redirect(url_for('index'))
    
    db = conectar_db()
    
    if request.method == 'POST':
        nome_turma = request.form.get('nome')
        if nome_turma:
            db.execute('INSERT INTO turmas (nome) VALUES (?)', (nome_turma,))
            db.commit()
        return redirect(url_for('gerenciar_turmas'))

    turmas = db.execute('SELECT * FROM turmas').fetchall()
    db.close()
    return render_template('gerenciar_turmas.html', turmas=turmas, nome_usuario=session.get('usuario_nome'))

@app.route('/excluir_turma/<int:id>')
def excluir_turma(id):
    db = conectar_db()
    db.execute('DELETE FROM turmas WHERE id = ?', (id,))
    db.commit()
    db.close()
    return redirect(url_for('gerenciar_turmas'))

if __name__ == '__main__':
    inicializar_db() 
    app.run(debug=True)