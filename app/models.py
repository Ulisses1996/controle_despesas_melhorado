from app import db, login_manager
from datetime import datetime
from sqlalchemy import Numeric, Index

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))

class Usuario(db.Model):
    __tablename__ = 'usuario'
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    transacoes           = db.relationship('Transacao',         backref='author', lazy='dynamic', cascade='all, delete-orphan')
    despesas_recorrentes = db.relationship('DespesaRecorrente', backref='author', lazy=True,      cascade='all, delete-orphan')
    rendas_recorrentes   = db.relationship('RendaRecorrente',   backref='author', lazy=True,      cascade='all, delete-orphan')
    categorias           = db.relationship('Categoria',         backref='author', lazy=True,      cascade='all, delete-orphan')

    @property
    def is_active(self):        return True
    @property
    def is_authenticated(self): return True
    @property
    def is_anonymous(self):     return False
    def get_id(self):           return str(self.id)

class Categoria(db.Model):
    __tablename__ = 'categoria'
    id         = db.Column(db.Integer, primary_key=True)
    nome       = db.Column(db.String(100), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id', ondelete='CASCADE'), nullable=False)
    transacoes           = db.relationship('Transacao',         backref='categoria', lazy=True)
    despesas_recorrentes = db.relationship('DespesaRecorrente', backref='categoria', lazy=True)
    __table_args__ = (
        db.UniqueConstraint('nome', 'usuario_id', name='uq_categoria_usuario'),
        Index('ix_categoria_usuario', 'usuario_id'),
    )

class Transacao(db.Model):
    __tablename__ = 'transacao'
    id           = db.Column(db.Integer, primary_key=True)
    descricao    = db.Column(db.String(200), nullable=False)
    valor        = db.Column(Numeric(10, 2), nullable=False)
    data         = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    tipo         = db.Column(db.String(10), nullable=False)   # 'Renda' | 'Despesa'
    parcela_info = db.Column(db.String(50), nullable=True)
    criada_em    = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey('categoria.id'), nullable=False)
    usuario_id   = db.Column(db.Integer, db.ForeignKey('usuario.id', ondelete='CASCADE'), nullable=False)
    __table_args__ = (
        Index('ix_transacao_usuario_data', 'usuario_id', 'data'),
        Index('ix_transacao_usuario_tipo', 'usuario_id', 'tipo'),
    )

class DespesaRecorrente(db.Model):
    __tablename__ = 'despesa_recorrente'
    id             = db.Column(db.Integer, primary_key=True)
    descricao      = db.Column(db.String(200), nullable=False)
    valor          = db.Column(Numeric(10, 2), nullable=False)
    dia_vencimento = db.Column(db.Integer, nullable=False)
    ativa          = db.Column(db.Boolean, default=True, nullable=False)
    categoria_id   = db.Column(db.Integer, db.ForeignKey('categoria.id'), nullable=False)
    usuario_id     = db.Column(db.Integer, db.ForeignKey('usuario.id', ondelete='CASCADE'), nullable=False)

class RendaRecorrente(db.Model):
    __tablename__ = 'renda_recorrente'
    id              = db.Column(db.Integer, primary_key=True)
    descricao       = db.Column(db.String(200), nullable=False)
    valor           = db.Column(Numeric(10, 2), nullable=False)
    dia_recebimento = db.Column(db.Integer, nullable=False)
    ativa           = db.Column(db.Boolean, default=True, nullable=False)
    usuario_id      = db.Column(db.Integer, db.ForeignKey('usuario.id', ondelete='CASCADE'), nullable=False)
