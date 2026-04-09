let dataAtual = new Date();
let labIdAtual = null;

const NOMES_MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
];

const formatarDataISO = (ano, mes, dia) => {
    return `${ano}-${String(mes + 1).padStart(2, '0')}-${String(dia).padStart(2, '0')}`;
};

const formatarDataBR = (dataISO) => {
    return dataISO.split('-').reverse().join('/');
};

async function apiFetch(url, options = {}) {
    try {
        const resposta = await fetch(url, options);
        const dados = await resposta.json();
        if (!resposta.ok) throw new Error(dados.mensagem || "Erro na requisição");
        return dados;
    } catch (erro) {
        console.error(`Erro API [${url}]:`, erro);
        throw erro;
    }
}


const loginForm = document.getElementById('login-form');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = loginForm.querySelector('button');
        const originalText = btn.innerText;

        const usuario = document.getElementById('username').value;
        const senha = document.getElementById('password').value;

        try {
            btn.innerText = "Autenticando...";
            btn.disabled = true;

            const resultado = await apiFetch('/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ usuario, senha })
            });

            window.location.href = resultado.tipo === 'admin' ? '/dashboard_admin' : '/dashboard_usuario';
            
        } catch (erro) {
            alert(erro.message);
            btn.innerText = originalText;
            btn.disabled = false;
        }
    });
}

async function abrirCalendario(id, nome) {
    labIdAtual = id;
    const modal = document.getElementById('modal-calendario');
    const titulo = document.getElementById('nome-lab-modal');
    
    if (modal && titulo) {
        titulo.innerText = nome;
        modal.style.display = "flex";

        await Promise.all([carregarTurmas(), renderizarCalendario()]);
    }
}

function fecharModal() {
    const modal = document.getElementById('modal-calendario');
    if (modal) modal.style.display = "none";
}

window.addEventListener('click', (e) => {
    const modal = document.getElementById('modal-calendario');
    const modalLista = document.getElementById('modal-lista');
    if (e.target === modal) fecharModal();
    if (e.target === modalLista) modalLista.style.display = 'none';
});

async function carregarTurmas() {
    const select = document.getElementById('select-turma');
    if (!select) return;

    try {
        const turmas = await apiFetch('/get_turmas');
        select.innerHTML = '<option value="">-- Escolha uma turma --</option>';
        turmas.forEach(t => {
            const option = new Option(t.nome, t.id);
            select.add(option);
        });
    } catch (e) {
        select.innerHTML = '<option color="red">Erro ao carregar turmas</option>';
    }
}

async function fazerReserva(data) {
    const turmaId = document.getElementById('select-turma').value;

    if (!turmaId) {
        alert("⚠️ Por favor, selecione uma turma primeiro.");
        return;
    }

    if (!confirm(`Confirmar reserva para o dia ${formatarDataBR(data)}?`)) return;

    try {
        await apiFetch('/reservar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lab_id: labIdAtual, turma_id: turmaId, data: data })
        });

        alert("✅ Reserva concluída com sucesso!");
        renderizarCalendario();
    } catch (e) {
        alert("❌ " + e.message);
    }
}

async function renderizarCalendario() {
    const grid = document.getElementById('calendario-grid');
    const mesAnoLabel = document.getElementById('mes-ano');
    if (!grid || !mesAnoLabel || !labIdAtual) return;

    grid.innerHTML = "<div class='loading'>Carregando...</div>";

    try {
        const reservas = await apiFetch(`/get_reservas/${labIdAtual}`);
        
        grid.innerHTML = "";
        const ano = dataAtual.getFullYear();
        const mes = dataAtual.getMonth();

        mesAnoLabel.innerText = `${NOMES_MESES[mes]} ${ano}`;

        const primeiroDiaSemana = new Date(ano, mes, 1).getDay();
        const ultimoDiaMes = new Date(ano, mes + 1, 0).getDate();

        ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'].forEach(d => {
            const dayHead = document.createElement('div');
            dayHead.className = 'dia-cabecalho';
            dayHead.innerText = d;
            grid.appendChild(dayHead);
        });

        for (let i = 0; i < primeiroDiaSemana; i++) grid.appendChild(document.createElement('div'));

        for (let dia = 1; dia <= ultimoDiaMes; dia++) {
            const dataISO = formatarDataISO(ano, mes, dia);
            const diaSemana = new Date(ano, mes, dia).getDay();
            const diaDiv = document.createElement('div');
            
            diaDiv.className = 'dia';
            diaDiv.innerText = dia;

            const reserva = reservas.find(r => r.data === dataISO);

            if (diaSemana === 0) {
                diaDiv.classList.add('domingo');
            } else if (reserva) {
                diaDiv.classList.add('reservado');
                diaDiv.title = `Professor: ${reserva.professor}\nTurma: ${reserva.turma}`;
                diaDiv.onclick = () => alert(`Ocupado por ${reserva.professor} - ${reserva.turma}`);
            } else {
                diaDiv.classList.add('livre');
                diaDiv.onclick = () => fazerReserva(dataISO);
            }
            
            grid.appendChild(diaDiv);
        }
    } catch (e) {
        grid.innerHTML = "<div class='erro'>Erro ao carregar calendário.</div>";
    }
}

function mudarMes(direcao) {
    dataAtual.setMonth(dataAtual.getMonth() + direcao);
    renderizarCalendario();
}