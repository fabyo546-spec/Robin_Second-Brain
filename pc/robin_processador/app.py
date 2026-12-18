from flask import Flask, render_template, send_from_directory
import os

app = Flask(__name__)

@app.route('/')
def index():
    notes_dir = os.path.join(os.path.dirname(__file__), '..', 'Robin', 'notas')
    confirmacoes_dir = os.path.join(os.path.dirname(__file__), '..', 'Robin', 'confirmacoes')
    
    notas = []
    for fname in os.listdir(notas_dir):
        if fname.endswith('.md'):
            notas.append(fname)
    
    confirmacoes = []
    for fname in os.listdir(confirmacoes_dir):
        if fname.endswith('.json'):
            confirmacoes.append(fname)
            
    return render_template('index.html', notas=notas, confirmacoes=confirmacoes)

@app.route('/notas')
def notas():
    notas_dir = os.path.join(os.path.dirname(__file__), '..', 'Robin', 'notas')
    notas = []
    for fname in os.listdir(notas_dir):
        if fname.endswith('.md'):
            notas.append(fname)
    return render_template('notas.html', notas=notas)

@app.route('/confirmacoes')
def confirmacoes():
    confirmacoes_dir = os.path.join(os.path.dirname(__file__), '..', 'Robin', 'confirmacoes')
    confirmacoes = []
    for fname in os.listdir(confirmacoes_dir):
        if fname.endswith('.json'):
            confirmacoes.append(fname)
    return render_template('confirmacoes.html', confirmacoes=confirmacoes)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)