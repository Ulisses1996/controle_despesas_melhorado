from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, Response
from app import db, bcrypt, CATEGORIAS_PADRAO
from .models import Transacao, Categoria, Usuario, DespesaRecorrente, RendaRecorrente
from flask_login import login_user, current_user, logout_user, login_required
from sqlalchemy import extract, func
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse
import csv, io, re

main = Blueprint('main', __name__)

MESES      = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
MESES_FULL = ["Janeiro","Fevereiro","Março","Abril","Maio","Junho",
              "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"]
TIPOS_VALIDOS = {'Renda', 'Despesa'}

# ─── helpers ────────────────────────────────────────────────────────────────

def get_or_create_categoria(nome, usuario):
    nome = nome.strip()[:100]
    cat = Categoria.query.filter_by(nome=nome, usuario_id=usuario.id).first()
    if not cat:
        cat = Categoria(nome=nome, author=usuario)
        db.session.add(cat)
        db.session.flush()
    return cat

def parse_decimal(value):
    """Converte string para Decimal com segurança. Retorna None se inválido."""
    try:
        v = Decimal(str(value).replace(',', '.').strip())
        return v if v > 0 else None
    except (InvalidOperation, TypeError, ValueError):
        return None

def garantir_categorias_padrao(usuario):
    existentes = {c.nome for c in Categoria.query.filter_by(usuario_id=usuario.id).all()}
    for nome in CATEGORIAS_PADRAO:
        if nome not in existentes:
            db.session.add(Categoria(nome=nome, author=usuario))
    db.session.commit()

def is_safe_url(target):
    """Verifica se o URL de redirect é seguro (mesmo host)."""
    if not target:
        return False
    ref_url  = urlparse(request.host_url)
    test_url = urlparse(target)
    return test_url.scheme in ('http', 'https') and ref_url.netloc == test_url.netloc

def kpis_da_query(query):
    """Calcula receitas/despesas/saldo usando agregação no banco (sem .all())."""
    resultado = db.session.query(
        Transacao.tipo,
        func.sum(Transacao.valor)
    ).filter(query.whereclause).group_by(Transacao.tipo).all()
    totais = {tipo: float(val) for tipo, val in resultado if val}
    receitas = totais.get('Renda', 0.0)
    despesas = totais.get('Despesa', 0.0)
    return receitas, despesas, receitas - despesas

# ─── autenticação ────────────────────────────────────────────────────────────

@main.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        if not username or not password:
            flash('Usuário e senha são obrigatórios.', 'danger')
            return redirect(url_for('main.register'))
        if len(username) < 3 or len(username) > 50:
            flash('Usuário deve ter entre 3 e 50 caracteres.', 'danger')
            return redirect(url_for('main.register'))
        if not re.match(r'^[a-zA-Z0-9_.-]+$', username):
            flash('Usuário só pode conter letras, números, _, . e -.', 'danger')
            return redirect(url_for('main.register'))
        if len(password) < 6:
            flash('A senha deve ter pelo menos 6 caracteres.', 'danger')
            return redirect(url_for('main.register'))
        if confirm and password != confirm:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('main.register'))
        if Usuario.query.filter_by(username=username).first():
            flash('Este nome de usuário já existe.', 'warning')
            return redirect(url_for('main.register'))

        hashed = bcrypt.generate_password_hash(password).decode('utf-8')
        user   = Usuario(username=username, password=hashed)
        db.session.add(user)
        db.session.flush()
        garantir_categorias_padrao(user)
        flash('Conta criada! Faça login.', 'success')
        return redirect(url_for('main.login'))
    return render_template('login_register.html', title='Cadastro', form_type='register')

@main.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = Usuario.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            garantir_categorias_padrao(user)
            login_user(user, remember=True)
            next_page = request.args.get('next')
            # FIX: validar open redirect
            if next_page and is_safe_url(next_page):
                return redirect(next_page)
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('main.index'))
        flash('Usuário ou senha incorretos.', 'danger')
    return render_template('login_register.html', title='Login', form_type='login')

@main.route("/logout", methods=['POST'])   # FIX: era GET — vulnerável a CSRF logout
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.login'))

# ─── painel principal ────────────────────────────────────────────────────────

@main.route("/")
@main.route("/index")
@login_required
def index():
    mes_filtro       = request.args.get('mes',       type=int)
    ano_filtro       = request.args.get('ano',       type=int, default=datetime.now().year)
    categoria_filtro = request.args.get('categoria', type=int)
    tipo_filtro      = request.args.get('tipo',      default='')
    busca            = request.args.get('busca',     default='').strip()[:100]
    pagina           = max(1, request.args.get('pagina', type=int, default=1))
    por_pagina       = 15

    # query base — usa lazy='dynamic' do relacionamento
    query = current_user.transacoes

    if mes_filtro:
        query = query.filter(extract('month', Transacao.data) == mes_filtro)
    if ano_filtro:
        query = query.filter(extract('year', Transacao.data) == ano_filtro)
    if categoria_filtro:
        query = query.filter(Transacao.categoria_id == categoria_filtro)
    if tipo_filtro in TIPOS_VALIDOS:
        query = query.filter(Transacao.tipo == tipo_filtro)
    if busca:
        query = query.filter(Transacao.descricao.ilike(f'%{busca}%'))

    total = query.count()
    total_paginas = max(1, (total + por_pagina - 1) // por_pagina)
    pagina = min(pagina, total_paginas)

    transacoes_pag = query.order_by(Transacao.data.desc(), Transacao.id.desc()) \
                          .offset((pagina - 1) * por_pagina) \
                          .limit(por_pagina).all()

    # KPIs via agregação no banco — reutiliza os mesmos filtros da query
    kpi_query = db.session.query(Transacao.tipo, func.sum(Transacao.valor))         .filter(Transacao.usuario_id == current_user.id)
    if mes_filtro:
        kpi_query = kpi_query.filter(extract('month', Transacao.data) == mes_filtro)
    if ano_filtro:
        kpi_query = kpi_query.filter(extract('year', Transacao.data) == ano_filtro)
    if categoria_filtro:
        kpi_query = kpi_query.filter(Transacao.categoria_id == categoria_filtro)
    if tipo_filtro in TIPOS_VALIDOS:
        kpi_query = kpi_query.filter(Transacao.tipo == tipo_filtro)
    if busca:
        kpi_query = kpi_query.filter(Transacao.descricao.ilike(f'%{busca}%'))
    total_receitas, total_despesas = 0.0, 0.0
    for tipo, val in kpi_query.group_by(Transacao.tipo).all():
        if tipo == 'Renda':     total_receitas = float(val)
        elif tipo == 'Despesa': total_despesas = float(val)
    saldo = total_receitas - total_despesas

    despesas_rec = DespesaRecorrente.query.filter_by(usuario_id=current_user.id, ativa=True).all()
    rendas_rec   = RendaRecorrente.query.filter_by(usuario_id=current_user.id, ativa=True).all()
    total_despesas_rec = sum(float(d.valor) for d in despesas_rec)
    total_rendas_rec   = sum(float(r.valor) for r in rendas_rec)

    categorias = Categoria.query.filter_by(usuario_id=current_user.id).order_by(Categoria.nome).all()

    anos_q = db.session.query(extract('year', Transacao.data)) \
               .filter(Transacao.usuario_id == current_user.id).distinct().all()
    anos = sorted([int(a[0]) for a in anos_q], reverse=True)
    if datetime.now().year not in anos:
        anos.insert(0, datetime.now().year)

    return render_template('index.html',
        transacoes=transacoes_pag,
        saldo=saldo,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        total_despesas_rec=total_despesas_rec,
        total_rendas_rec=total_rendas_rec,
        despesas_recorrentes=despesas_rec,
        rendas_recorrentes=rendas_rec,
        categorias=categorias,
        anos=anos,
        mes_filtro=mes_filtro,
        ano_filtro=ano_filtro,
        categoria_filtro=categoria_filtro,
        tipo_filtro=tipo_filtro,
        busca=busca,
        pagina=pagina,
        total_paginas=total_paginas,
        total_transacoes=total,
        title='Painel de Controle'
    )

# ─── transações ──────────────────────────────────────────────────────────────

@main.route("/adicionar", methods=['POST'])
@login_required
def adicionar_transacao():
    try:
        descricao = request.form.get('descricao', '').strip()
        if not descricao:
            flash('Descrição não pode ficar em branco.', 'danger')
            return redirect(url_for('main.index'))

        tipo = request.form.get('tipo', '')
        if tipo not in TIPOS_VALIDOS:
            flash('Tipo de transação inválido.', 'danger')
            return redirect(url_for('main.index'))

        valor = parse_decimal(request.form.get('valor'))
        if valor is None:
            flash('Valor inválido. Informe um número positivo.', 'danger')
            return redirect(url_for('main.index'))

        data_str = request.form.get('data', '')
        try:
            data = datetime.strptime(data_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Data inválida.', 'danger')
            return redirect(url_for('main.index'))

        categoria_id = int(request.form.get('categoria', 0))
        cat = Categoria.query.filter_by(id=categoria_id, usuario_id=current_user.id).first()
        if not cat:
            flash('Categoria inválida.', 'danger')
            return redirect(url_for('main.index'))

        if cat.nome == 'Outros':
            outra = request.form.get('outra_categoria', '').strip()
            if outra:
                cat = get_or_create_categoria(outra, current_user)
                categoria_id = cat.id

        db.session.add(Transacao(
            descricao=descricao, valor=valor, data=data,
            tipo=tipo, categoria_id=categoria_id, author=current_user
        ))
        db.session.commit()
        flash('Transação adicionada!', 'success')
    except Exception:
        db.session.rollback()
        flash('Erro inesperado ao adicionar transação.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/adicionar_parcelada", methods=['POST'])
@login_required
def adicionar_parcelada():
    try:
        descricao    = request.form.get('descricao', '').strip()
        valor_total  = parse_decimal(request.form.get('valor_total'))
        num_parcelas = int(request.form.get('num_parcelas', 0))
        data_compra  = datetime.strptime(request.form.get('data_compra'), '%Y-%m-%d').date()
        categoria_id = int(request.form.get('categoria_parcelada', 0))

        if not descricao:
            flash('Descrição não pode ficar em branco.', 'danger')
            return redirect(url_for('main.index'))
        if valor_total is None:
            flash('Valor total inválido.', 'danger')
            return redirect(url_for('main.index'))
        if not (1 <= num_parcelas <= 360):
            flash('Número de parcelas deve ser entre 1 e 360.', 'danger')
            return redirect(url_for('main.index'))

        cat = Categoria.query.filter_by(id=categoria_id, usuario_id=current_user.id).first()
        if not cat:
            flash('Categoria inválida.', 'danger')
            return redirect(url_for('main.index'))

        valor_parcela = round(valor_total / num_parcelas, 2)
        for i in range(num_parcelas):
            db.session.add(Transacao(
                descricao=f"{descricao} ({i+1}/{num_parcelas})",
                valor=valor_parcela,
                data=data_compra + relativedelta(months=i),
                tipo='Despesa',
                categoria_id=categoria_id,
                parcela_info=f"{i+1}/{num_parcelas}",
                author=current_user
            ))
        db.session.commit()
        flash(f'{num_parcelas} parcelas adicionadas!', 'success')
    except Exception:
        db.session.rollback()
        flash('Erro ao adicionar compra parcelada.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/excluir/<int:transacao_id>", methods=['POST'])
@login_required
def excluir_transacao(transacao_id):
    t = Transacao.query.filter_by(id=transacao_id, usuario_id=current_user.id).first()
    if t:
        db.session.delete(t)
        db.session.commit()
        flash('Transação excluída.', 'success')
    else:
        flash('Transação não encontrada.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/editar/<int:transacao_id>", methods=['GET', 'POST'])
@login_required
def editar_transacao(transacao_id):
    t = Transacao.query.filter_by(id=transacao_id, usuario_id=current_user.id).first()
    if not t:
        flash('Transação não encontrada.', 'danger')
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        descricao = request.form.get('descricao', '').strip()
        tipo      = request.form.get('tipo', '')
        if not descricao:
            flash('Descrição não pode ficar em branco.', 'danger')
            return redirect(url_for('main.editar_transacao', transacao_id=t.id))
        if tipo not in TIPOS_VALIDOS:
            flash('Tipo inválido.', 'danger')
            return redirect(url_for('main.editar_transacao', transacao_id=t.id))
        valor = parse_decimal(request.form.get('valor'))
        if valor is None:
            flash('Valor inválido.', 'danger')
            return redirect(url_for('main.editar_transacao', transacao_id=t.id))
        cat = Categoria.query.filter_by(
            id=int(request.form.get('categoria', 0)), usuario_id=current_user.id).first()
        if not cat:
            flash('Categoria inválida.', 'danger')
            return redirect(url_for('main.editar_transacao', transacao_id=t.id))
        try:
            t.descricao    = descricao
            t.valor        = valor
            t.data         = datetime.strptime(request.form.get('data'), '%Y-%m-%d').date()
            t.tipo         = tipo
            t.categoria_id = cat.id
            t.parcela_info = request.form.get('parcela_info', '').strip() or None
            db.session.commit()
            flash('Transação atualizada!', 'success')
            return redirect(url_for('main.index'))
        except Exception:
            db.session.rollback()
            flash('Erro ao atualizar.', 'danger')

    categorias = Categoria.query.filter_by(usuario_id=current_user.id).order_by(Categoria.nome).all()
    return render_template('editar_transacao.html', title='Editar Transação',
                           transacao=t, categorias=categorias)

# ─── recorrentes ─────────────────────────────────────────────────────────────

@main.route("/adicionar_recorrente", methods=['POST'])
@login_required
def adicionar_recorrente():
    try:
        descricao = request.form.get('descricao', '').strip()
        valor = parse_decimal(request.form.get('valor'))
        dia   = int(request.form.get('dia_vencimento', 0))
        cat_id = int(request.form.get('categoria_recorrente', 0))

        if not descricao: flash('Descrição obrigatória.', 'danger'); return redirect(url_for('main.index'))
        if valor is None: flash('Valor inválido.', 'danger'); return redirect(url_for('main.index'))
        if not (1 <= dia <= 31): flash('Dia deve ser entre 1 e 31.', 'danger'); return redirect(url_for('main.index'))

        cat = Categoria.query.filter_by(id=cat_id, usuario_id=current_user.id).first()
        if not cat: flash('Categoria inválida.', 'danger'); return redirect(url_for('main.index'))

        db.session.add(DespesaRecorrente(
            descricao=descricao, valor=valor, dia_vencimento=dia,
            categoria_id=cat.id, author=current_user
        ))
        db.session.commit()
        flash('Despesa recorrente salva!', 'success')
    except Exception:
        db.session.rollback()
        flash('Erro ao salvar despesa recorrente.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/excluir_recorrente/<int:rec_id>", methods=['POST'])
@login_required
def excluir_recorrente(rec_id):
    r = DespesaRecorrente.query.filter_by(id=rec_id, usuario_id=current_user.id).first()
    if r:
        db.session.delete(r); db.session.commit()
        flash('Despesa recorrente removida.', 'success')
    else:
        flash('Item não encontrado.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/adicionar_renda_recorrente", methods=['POST'])
@login_required
def adicionar_renda_recorrente():
    try:
        descricao = request.form.get('descricao', '').strip()
        valor = parse_decimal(request.form.get('valor'))
        dia   = int(request.form.get('dia_recebimento', 0))

        if not descricao: flash('Descrição obrigatória.', 'danger'); return redirect(url_for('main.index'))
        if valor is None: flash('Valor inválido.', 'danger'); return redirect(url_for('main.index'))
        if not (1 <= dia <= 31): flash('Dia deve ser entre 1 e 31.', 'danger'); return redirect(url_for('main.index'))

        db.session.add(RendaRecorrente(
            descricao=descricao, valor=valor, dia_recebimento=dia, author=current_user
        ))
        db.session.commit()
        flash('Renda recorrente salva!', 'success')
    except Exception:
        db.session.rollback()
        flash('Erro ao salvar renda recorrente.', 'danger')
    return redirect(url_for('main.index'))

@main.route("/excluir_renda_recorrente/<int:rec_id>", methods=['POST'])
@login_required
def excluir_renda_recorrente(rec_id):
    r = RendaRecorrente.query.filter_by(id=rec_id, usuario_id=current_user.id).first()
    if r:
        db.session.delete(r); db.session.commit()
        flash('Renda recorrente removida.', 'success')
    else:
        flash('Item não encontrado.', 'danger')
    return redirect(url_for('main.index'))

# ─── exportação CSV ──────────────────────────────────────────────────────────

@main.route("/exportar_csv")
@login_required
def exportar_csv():
    mes_filtro       = request.args.get('mes',       type=int)
    ano_filtro       = request.args.get('ano',       type=int)
    categoria_filtro = request.args.get('categoria', type=int)
    tipo_filtro      = request.args.get('tipo',      default='')
    busca            = request.args.get('busca',     default='').strip()[:100]

    query = Transacao.query.filter_by(usuario_id=current_user.id)
    if mes_filtro:       query = query.filter(extract('month', Transacao.data) == mes_filtro)
    if ano_filtro:       query = query.filter(extract('year',  Transacao.data) == ano_filtro)
    if categoria_filtro: query = query.filter(Transacao.categoria_id == categoria_filtro)
    if tipo_filtro in TIPOS_VALIDOS: query = query.filter(Transacao.tipo == tipo_filtro)
    if busca:            query = query.filter(Transacao.descricao.ilike(f'%{busca}%'))

    output = io.StringIO()
    # BOM para Excel reconhecer UTF-8
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')
    writer.writerow(['Data', 'Descrição', 'Categoria', 'Tipo', 'Valor (R$)', 'Parcela'])
    for t in query.order_by(Transacao.data.desc()).all():
        writer.writerow([
            t.data.strftime('%d/%m/%Y'),
            t.descricao,
            t.categoria.nome,
            t.tipo,
            f"{float(t.valor):.2f}".replace('.', ','),
            t.parcela_info or ''
        ])
    output.seek(0)
    nome_arquivo = f"transacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        output.getvalue(),
        mimetype='text/csv; charset=utf-8-sig',
        headers={'Content-Disposition': f'attachment; filename={nome_arquivo}'}
    )

# ─── gráficos ────────────────────────────────────────────────────────────────

@main.route("/dados_grafico_pizza")
@login_required
def dados_grafico_pizza():
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)
    query = db.session.query(Categoria.nome, func.sum(Transacao.valor)) \
        .join(Categoria, Transacao.categoria_id == Categoria.id) \
        .filter(Transacao.usuario_id == current_user.id, Transacao.tipo == 'Despesa')
    if mes: query = query.filter(extract('month', Transacao.data) == mes)
    if ano: query = query.filter(extract('year',  Transacao.data) == ano)
    dados = query.group_by(Categoria.nome).order_by(func.sum(Transacao.valor).desc()).all()
    return jsonify({item[0]: round(float(item[1]), 2) for item in dados})

@main.route("/dados_grafico_barras")
@login_required
def dados_grafico_barras():
    ano = request.args.get('ano', type=int, default=datetime.now().year)
    rendas   = {m: 0.0 for m in range(1, 13)}
    despesas = {m: 0.0 for m in range(1, 13)}
    for mes, val in db.session.query(extract('month', Transacao.data), func.sum(Transacao.valor)) \
            .filter(Transacao.usuario_id == current_user.id, Transacao.tipo == 'Renda',
                    extract('year', Transacao.data) == ano) \
            .group_by(extract('month', Transacao.data)).all():
        rendas[int(mes)] = round(float(val), 2)
    for mes, val in db.session.query(extract('month', Transacao.data), func.sum(Transacao.valor)) \
            .filter(Transacao.usuario_id == current_user.id, Transacao.tipo == 'Despesa',
                    extract('year', Transacao.data) == ano) \
            .group_by(extract('month', Transacao.data)).all():
        despesas[int(mes)] = round(float(val), 2)
    return jsonify({'labels': MESES, 'rendas': list(rendas.values()), 'despesas': list(despesas.values())})
