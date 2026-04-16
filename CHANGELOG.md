# Changelog - Sistema de Controle de Despesas

## Versão 2.0 - Melhorias Implementadas

### 🆕 Novas Funcionalidades

#### 1. Renda Recorrente (Salário)
- **Nova funcionalidade**: Cadastro de rendas fixas mensais
- **Localização**: Nova seção "Renda Recorrente" na barra lateral
- **Uso**: Ideal para salários, pensões, aluguéis recebidos, etc.
- **Campos**: Descrição, valor mensal e dia de recebimento

#### 2. Categoria "Outro" Personalizável
- **Nova funcionalidade**: Possibilidade de criar categorias personalizadas
- **Como usar**: 
  1. Selecione "Outros" na lista de categorias
  2. Um campo adicional aparecerá para você digitar a categoria desejada
  3. A nova categoria será criada automaticamente e ficará disponível para uso futuro
- **Benefício**: Flexibilidade total para categorizar despesas específicas

### 🔧 Melhorias Técnicas

#### 3. Correção dos Gráficos
- **Problema resolvido**: Gráfico de barras muito grande causando rolagem infinita
- **Solução**: Altura fixa de 300px para ambos os gráficos
- **Resultado**: Interface mais estável e navegação fluida

#### 4. Modo Escuro Aprimorado
- **Melhorias implementadas**:
  - Cores mais suaves e agradáveis aos olhos
  - Melhor contraste para facilitar a leitura
  - Sidebar com melhor visibilidade
  - Textos mais legíveis em todas as seções
- **Cores atualizadas**:
  - Fundo: Azul escuro suave (#1a1d23)
  - Cards: Cinza azulado (#2d3748)
  - Texto: Branco suave (#e9ecef)
  - Bordas: Cinza médio (#4a5568)

### 🗂️ Estrutura de Arquivos

#### Arquivos Modificados:
- `app/models.py` - Adicionado modelo RendaRecorrente
- `app/routes.py` - Novas rotas e lógica para categoria personalizada
- `app/templates/index.html` - Interface atualizada com novos formulários
- `app/static/style.css` - Melhorias no modo escuro e responsividade
- `run.py` - Configuração para aceitar conexões externas

#### Novos Arquivos:
- `CHANGELOG.md` - Este arquivo de mudanças
- `README.md` - Documentação completa atualizada

### 📋 Como Usar as Novas Funcionalidades

#### Renda Recorrente:
1. Na barra lateral, clique em "Renda Recorrente"
2. Preencha a descrição (ex: "Salário")
3. Informe o valor mensal
4. Defina o dia de recebimento (1-31)
5. Clique em "Salvar Renda Recorrente"

#### Categoria Personalizada:
1. Ao adicionar uma transação, selecione "Outros" na categoria
2. Um novo campo aparecerá automaticamente
3. Digite o nome da nova categoria
4. Complete a transação normalmente
5. A categoria ficará disponível para uso futuro

### 🎨 Melhorias Visuais

- Interface mais moderna e profissional
- Modo escuro mais confortável para os olhos
- Gráficos com tamanho otimizado
- Melhor organização dos formulários
- Transições suaves entre temas

### 🔄 Compatibilidade

- Mantém total compatibilidade com dados existentes
- Não requer migração de banco de dados
- Funciona com Python 3.11+
- Interface responsiva para desktop e mobile

---

**Data da atualização**: Setembro 2024
**Versão anterior**: 1.0
**Versão atual**: 2.0

