# Guia: Python + MySQL com Docker Compose

Neste guia você vai montar um pequeno **sistema de biblioteca** no terminal. Para isso, você vai:

1. Subir um servidor **MySQL** dentro de um container, configurado por um arquivo do **Docker Compose**.
2. Criar um ambiente **Python** e instalar o driver de conexão com o MySQL.
3. Rodar e entender um programa com **menu** que cadastra, lista, busca, empresta, devolve e exclui livros, usando `insert`, `select`, `update` e `delete`.

Não é preciso instalar o MySQL no seu computador. Ele roda todo dentro do Docker.

---

## Sumário

- [1. Pré-requisitos](#1-pré-requisitos)
- [2. O que tem nesta pasta](#2-o-que-tem-nesta-pasta)
- [3. Subindo o MySQL com Docker Compose](#3-subindo-o-mysql-com-docker-compose)
- [4. Acessando o MySQL pelo terminal](#4-acessando-o-mysql-pelo-terminal)
- [5. Preparando o Python](#5-preparando-o-python)
- [6. Rodando o sistema](#6-rodando-o-sistema)
- [7. Entendendo o código](#7-entendendo-o-código)
- [8. Comandos úteis do Docker Compose](#8-comandos-úteis-do-docker-compose)
- [9. Problemas comuns](#9-problemas-comuns)
- [10. Desafios](#10-desafios)

---

## 1. Pré-requisitos

| Ferramenta                                                                                                   | Para quê                   | Como conferir                                                          |
| ------------------------------------------------------------------------------------------------------------ | -------------------------- | ---------------------------------------------------------------------- |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS) ou Docker Engine (Linux)   | Rodar o MySQL em container | `docker compose version`                                               |
| [Python](https://www.python.org/downloads/) **3.14** (exatamente: a 3.15 não funciona com o driver do MySQL) | Rodar o programa           | `py -3.14 --version` (Windows) ou `python3.14 --version` (macOS/Linux) |
| Um editor de código, por exemplo o VS Code                                                                   | Editar os arquivos         | —                                                                      |

> **Windows:** o Docker Desktop precisa estar **aberto** (ícone da baleia ativo) para os comandos `docker` funcionarem.

### Instalando o Python 3.14 no Windows

No Windows, a forma recomendada de instalar o Python é o **Python Install Manager**, baixado na [página de downloads do Python](https://www.python.org/downloads/windows/). Ele instala o comando **`py`**, que gerencia as versões do Python. Depois de instalar o gerenciador, abra o PowerShell e rode:

```powershell
py install 3.14     # instala o Python 3.14
py list             # lista as versões instaladas
py -3.14 --version  # confere: deve mostrar Python 3.14.x
```

O `py -3.14` roda **exatamente** o Python 3.14, mesmo que existam outras versões instaladas. Por isso o guia usa esse comando no Windows, e não apenas `python`.

> Se você já tem o Python instalado pelo instalador tradicional (o arquivo `.exe` com a opção "Add python.exe to PATH"), o comando `py -3.14` também funciona, desde que a versão 3.14 esteja instalada.

---

## 2. O que tem nesta pasta

```
guia-python-mysql-docker/
├── README.md               ← este guia
├── docker-compose.yml      ← configuração do container MySQL
├── requirements.txt        ← biblioteca Python necessária
├── biblioteca.py           ← o programa com o menu
└── sql/
    └── 01_criar_tabelas.sql  ← cria a tabela e insere os livros iniciais
```

**Todos os comandos deste guia devem ser executados de dentro desta pasta.** Abra o terminal e entre nela:

```sh
cd caminho/para/guia-python-mysql-docker
```

---

## 3. Subindo o MySQL com Docker Compose

### 3.1 Entendendo o `docker-compose.yml`

O Docker Compose lê um arquivo YAML que descreve os containers que você quer rodar. O nosso tem um único serviço, chamado `mysql`:

```yaml
services:
  mysql:
    image: mysql:26 # imagem oficial do MySQL, versão 26
    environment:
      MYSQL_ROOT_PASSWORD: "123456" # senha do usuário root
      MYSQL_DATABASE: biblioteca # banco criado automaticamente
      LANG: C.UTF-8 # acentos corretos (UTF-8)
    ports:
      - "127.0.0.1:3306:3306" # porta do seu PC : porta do container
    volumes:
      - dados_mysql:/var/lib/mysql # onde o MySQL guarda os dados
      - ./sql:/docker-entrypoint-initdb.d:ro # scripts executados na 1ª vez
    healthcheck: # como o Docker sabe se o MySQL está pronto
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "--silent"]
      interval: 10s
      start_period: 60s
      start_interval: 1s

volumes:
  dados_mysql: # volume nomeado, gerenciado pelo Docker
```

Os pontos mais importantes:

- **`image`**: `mysql:26` usa a versão mais recente do **MySQL 26**, hoje a 26.10. Desde 2026, as versões novas do MySQL são numeradas por **ano.mês**: a 26.10 saiu em outubro de 2026. Elas fazem parte da linha **Innovation**, que traz os recursos mais novos a cada trimestre. A tag `26` acompanha as versões lançadas em 2026, mas nunca salta para a 27. Por isso, dependendo de quando você baixou a imagem, a versão exata pode ser diferente da de um colega.
- **`environment`**: a imagem do MySQL lê `MYSQL_ROOT_PASSWORD` e `MYSQL_DATABASE` na primeira vez que sobe. Elas definem a senha do `root` e criam o banco `biblioteca`. Já o `LANG: C.UTF-8` diz aos programas do container que o texto está em UTF-8. Sem ele, o cliente `mysql` de dentro do container usa outra codificação, e os acentos de "Memórias" e "Brás" são gravados e exibidos errados.
- **`ports`**: `"127.0.0.1:3306:3306"` liga a porta 3306 do seu computador à porta 3306 do container. É por isso que o Python consegue se conectar em `127.0.0.1:3306`. O `127.0.0.1:` do início faz a porta aceitar conexões só do seu próprio computador, e não da rede.
- **`volumes`**:
  - `dados_mysql` guarda os dados do banco **fora** do container. Você pode parar e remover o container sem perder seus livros.
  - `./sql` coloca a pasta `sql/` dentro do container, em `/docker-entrypoint-initdb.d`. Todo arquivo `.sql` dessa pasta é executado automaticamente, em ordem alfabética, **apenas na primeira inicialização**, ou seja, quando o volume de dados ainda está vazio.
- **`healthcheck`**: o MySQL leva alguns segundos para ficar pronto. O comando `mysqladmin ping` pergunta ao servidor se ele está no ar, e o container é marcado como `healthy` quando o servidor responde. Durante a inicialização (`start_period`, até 60 segundos), o teste roda a cada 1 segundo (`start_interval`). Depois disso, a cada 10 segundos (`interval`).

O container **não** inicia sozinho quando você liga o computador. Sempre que for estudar, suba o MySQL com o comando da [seção 3.3](#33-subindo-o-container). Seus dados continuam lá.

> ⚠️ A senha `123456` serve só para estudo, na sua máquina. Nunca use uma senha assim em um servidor de verdade.

### 3.2 O script de criação das tabelas

O arquivo `sql/01_criar_tabelas.sql` cria a tabela `livro` e cadastra três livros para você já ter dados para consultar:

```sql
use biblioteca;

create table livro (
    id int primary key auto_increment not null,
    isbn char(13) unique not null,
    titulo varchar(250) not null,
    autor varchar(150) not null,
    ano_publicacao int not null,
    preco decimal(8,2) not null,
    exemplares int not null default 1
);

insert into livro (isbn, titulo, autor, ano_publicacao, preco, exemplares) values
    ('9788500000001', 'Dom Casmurro', 'Machado de Assis', 1899, 29.90, 3),
    ('9788500000002', 'Memórias Póstumas de Brás Cubas', 'Machado de Assis', 1881, 34.50, 2),
    ('9788500000003', 'Vidas Secas', 'Graciliano Ramos', 1938, 39.90, 1);
```

- **`isbn`** é o código que identifica um livro. A coluna é `unique`, então não pode haver dois livros com o mesmo ISBN. Os ISBNs acima são fictícios, para ficarem fáceis de digitar.
- **`preco`** é `decimal(8,2)`: até 8 dígitos, dos quais 2 depois da vírgula. Para dinheiro, use `decimal` e não `float` (veja a [seção 7.6](#76-preço-com-decimal-e-não-float)).
- **`exemplares`** é quantos exemplares estão disponíveis na estante. Ele diminui quando alguém pega o livro emprestado e aumenta na devolução.

### 3.3 Subindo o container

```sh
docker compose up -d --wait
```

- `up` cria e inicia os containers descritos no `docker-compose.yml`.
- `-d` (_detached_) roda em segundo plano e devolve o terminal para você.
- `--wait` só termina quando o healthcheck indicar que o MySQL está pronto.

Na primeira vez o Docker baixa a imagem do MySQL, o que pode levar alguns minutos. No final, algo assim aparece:

```
 ✔ Container guia-python-mysql-docker-mysql-1  Healthy
```

Para conferir o estado do container:

```sh
docker compose ps
```

A coluna `STATUS` deve mostrar `Up ... (healthy)`.

---

## 4. Acessando o MySQL pelo terminal

Você pode abrir o cliente `mysql` que já vem **dentro** do container:

```sh
docker compose exec mysql mysql -uroot -p123456 biblioteca
```

Lendo o comando por partes: `docker compose exec mysql` executa um comando dentro do serviço `mysql`. O resto, `mysql -uroot -p123456 biblioteca`, é o comando executado: o cliente do MySQL, com usuário `root`, senha `123456`, conectando no banco `biblioteca`.

Teste:

```sql
show tables;
select * from livro;
exit
```

> Se você usa uma ferramenta gráfica, como o MySQL Workbench, o DBeaver ou a extensão do VS Code, conecte com **host** `127.0.0.1`, **porta** `3306`, **usuário** `root` e **senha** `123456`.

---

## 5. Preparando o Python

### 5.1 Criar um ambiente virtual

Um **ambiente virtual** (venv) é uma pasta com um Python separado só para este projeto. As bibliotecas instaladas nele não se misturam com as de outros projetos.

O venv usa a versão do Python que o criou. Por isso, crie-o chamando **explicitamente o Python 3.14**. Se você usar só `python` ou `python3`, pode acabar com outra versão instalada no computador.

**macOS / Linux:**

```sh
python3.14 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
```

> No Windows, se aparecer um erro dizendo que a execução de scripts está desabilitada, rode uma vez
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente ativar de novo.

Com o ambiente ativado, o terminal mostra `(.venv)` no começo da linha. **Sempre ative o ambiente antes de rodar o programa.**

Confira a versão com o ambiente ativado:

```sh
python --version
```

A resposta precisa começar com `Python 3.14`. Se aparecer outra versão, veja "Versão errada do Python" na [seção 9](#9-problemas-comuns).

### 5.2 Instalar o driver do MySQL

```sh
pip install -r requirements.txt
```

Isso instala o `mysql-connector-python`, a biblioteca oficial da Oracle para conectar o Python ao MySQL.

O `requirements.txt` contém `mysql-connector-python==26.*`. O `==26.*` quer dizer "qualquer versão 26": o pip instala a mais recente da linha 26 (26.10, 26.11...), mas nunca a 27. Assim todos usam versões compatíveis com o código deste guia.

---

## 6. Rodando o sistema

Com o container rodando (`docker compose ps`) e o venv ativado:

```sh
python biblioteca.py
```

O menu aparece e **se repete depois de cada operação**, até você escolher `0`:

```
====== BIBLIOTECA ======
1 - Cadastrar livro
2 - Listar todos os livros
3 - Buscar por autor
4 - Buscar por parte do título
5 - Consultar por ISBN
6 - Emprestar livro
7 - Devolver livro
8 - Excluir livro
0 - Sair
Escolha uma opção:
```

| Opção | O que faz                          | SQL usado                                                                         |
| ----- | ---------------------------------- | --------------------------------------------------------------------------------- |
| 1     | Cadastra um livro                  | `insert into livro (...) values (%s, %s, %s, %s, %s, %s)`                         |
| 2     | Lista todos, em ordem de título    | `select * from livro order by titulo`                                             |
| 3     | Busca pelo nome **exato** do autor | `select * from livro where autor = %s`                                            |
| 4     | Busca por **parte** do título      | `select * from livro where titulo like %s`                                        |
| 5     | Mostra **um** livro pelo ISBN      | `select * from livro where isbn = %s`                                             |
| 6     | Empresta: tira 1 exemplar          | `update livro set exemplares = exemplares - 1 where isbn = %s and exemplares > 0` |
| 7     | Devolve: soma 1 exemplar           | `update livro set exemplares = exemplares + 1 where isbn = %s`                    |
| 8     | Exclui pelo ISBN                   | `delete from livro where isbn = %s`                                               |
| 0     | Sai do programa                    | —                                                                                 |

### Roteiro sugerido

Faça na ordem e observe o resultado de cada passo:

1. **Opção 2**: veja os três livros que o script SQL cadastrou.
2. **Opção 3**, autor `Machado de Assis`: aparecem **2** livros. Agora digite só `Machado`: aparece **nenhum**, porque `=` exige o texto exato.
3. **Opção 4**, título `vidas`: encontra "**Vidas** Secas". O `like` acha uma parte do texto e, neste banco, não diferencia maiúsculas de minúsculas.
4. **Opção 1**: cadastre um livro que você leu. O ISBN precisa ter 13 caracteres, e no preço você pode usar vírgula ou ponto.
5. **Opção 1** de novo, com o **mesmo ISBN**: veja o erro de chave duplicada. O programa continua rodando.
6. **Opção 5**, ISBN `9788500000003`: "Vidas Secas" tem **1** exemplar.
7. **Opção 6** com esse ISBN: o empréstimo é registrado. Repita a opção 6: agora **não é possível**, porque não sobrou exemplar.
8. **Opção 7** com o mesmo ISBN: o exemplar volta.
9. **Opção 8**: exclua o livro que você cadastrou e liste de novo (opção 2).
10. Digite `9` ou uma letra no menu: aparece "Opção inválida!". Para terminar, digite **`0`**.
11. Confira tudo também pelo terminal do MySQL ([seção 4](#4-acessando-o-mysql-pelo-terminal)).

---

## 7. Entendendo o código

Abra o `biblioteca.py` no editor e acompanhe.

### 7.1 Visão geral

O programa tem uma **classe**, `Livro`, que representa um livro da tabela ([seção 7.4](#74-cada-linha-vira-um-livro)), e várias **funções**, cada uma com uma responsabilidade:

| Função                                                         | Papel                                                    |
| -------------------------------------------------------------- | -------------------------------------------------------- |
| `conectar()`                                                   | Abre e devolve uma conexão com o banco                   |
| `linha_para_livro()`                                           | Transforma uma linha do resultado em um objeto `Livro`   |
| `buscar_um()` / `buscar_todos()`                               | Buscam o resultado de um `select` já como `Livro`        |
| `mostrar_livro()` / `mostrar_livros()`                         | Imprimem um livro ou uma lista de livros                 |
| `cadastrar_livro()`, `listar_livros()`, ..., `excluir_livro()` | Uma função para cada opção do menu                       |
| `mostrar_menu()`                                               | Imprime as opções                                        |
| `main()`                                                       | O loop do menu, que chama a função certa para cada opção |

No final do arquivo:

```python
if __name__ == "__main__":
    main()
```

Isso faz o `main()` rodar quando você executa `python biblioteca.py`.

Todas as funções têm **tipos declarados**, como `-> None` ou `livro: Livro`. Isso é explicado na [seção 7.9](#79-tipos-declarados-type-hints).

### 7.2 O menu que se repete

```python
def main() -> None:
    while True:
        mostrar_menu()
        opcao = input("Escolha uma opção: ").strip()
        print()

        try:
            if opcao == "1":
                cadastrar_livro()
            elif opcao == "2":
                listar_livros()
            # ... demais opções ...
            elif opcao == "0":
                print("Até logo!")
                break
            else:
                print("Opção inválida! Escolha um número do menu.")
        except mysql.connector.Error as e:
            print("Erro no banco de dados:", e)
        except (ValueError, InvalidOperation):
            print("Valor inválido! Digite apenas números onde for pedido.")
```

- **`while True:`** repete o bloco para sempre. A única saída é o **`break`**, executado quando a opção é `"0"`.
- A opção é comparada como **texto** (`"1"`, e não `1`). Assim, se a pessoa digitar uma letra, o programa cai no `else` em vez de dar erro.
- `.strip()` remove espaços digitados sem querer antes ou depois do número.
- O `print()` sem nada imprime uma linha em branco, que separa o menu do resultado da operação.
- O **`try/except` fica dentro do loop**. Se uma operação der erro, como um ISBN repetido ou letras no lugar do ano, a mensagem aparece e o menu **volta**, em vez de o programa fechar.

### 7.3 Conectando: a função `conectar()`

```python
def conectar() -> PooledMySQLConnection | MySQLConnectionAbstract:
    return mysql.connector.connect(user="root", password="123456", host="127.0.0.1", database="biblioteca")
```

Os dados de conexão ficam **em um só lugar**. Se a senha ou a porta mudarem, você altera uma linha só. Os valores precisam bater com o `docker-compose.yml`.

Cada operação abre a própria conexão e a fecha no final:

```python
def listar_livros() -> None:
    with conectar() as conexao, conexao.cursor(dictionary=True) as c:
        c.execute("select * from livro order by titulo")
        mostrar_livros(buscar_todos(c))
```

O `buscar_todos(c)` chama o `c.fetchall()` e transforma cada linha em um `Livro` (veja a [seção 7.4](#74-cada-linha-vira-um-livro)).

| Parte                                                   | O que faz                                                                                                                                                                                                 |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `with conectar() as conexao, conexao.cursor(...) as c:` | Abre a conexão e cria um **cursor**, o objeto que envia comandos SQL e recebe os resultados. O `with` garante que os dois sejam **fechados automaticamente** no fim do bloco, mesmo se acontecer um erro. |
| `cursor(dictionary=True)`                               | Cria um cursor que devolve cada linha como **dicionário** (`{"titulo": "Dom Casmurro", ...}`). Sem essa opção, cada linha vem como **tupla** (`(1, '978...', 'Dom Casmurro', ...)`).                      |
| `c.execute(sql, parametros)`                            | Executa um comando SQL                                                                                                                                                                                    |
| `c.fetchall()`                                          | Retorna **todas** as linhas do resultado, em uma lista                                                                                                                                                    |
| `c.fetchone()`                                          | Retorna **uma** linha, ou `None` se não houver resultado                                                                                                                                                  |
| `conexao.commit()`                                      | **Confirma** as alterações (insert, update e delete)                                                                                                                                                      |
| `c.rowcount`                                            | Quantas linhas o último comando afetou                                                                                                                                                                    |
| `c.lastrowid`                                           | O `id` gerado pelo último `insert` (coluna `auto_increment`)                                                                                                                                              |

> 💡 Por que não abrir **uma** conexão no início e usá-la durante todo o programa? O MySQL abre uma transação na primeira consulta, e enquanto ela estiver aberta o programa continua vendo os dados como estavam naquele momento. Se outra pessoa, ou você mesmo pelo terminal, alterasse a tabela, o programa não veria a mudança. Abrindo uma conexão por operação, cada opção do menu enxerga os dados atuais.

### 7.4 Cada linha vira um `Livro`

O caminho de um livro, do banco até a tela, tem três etapas: **linha do MySQL → dicionário → objeto `Livro`**.

#### Etapa 1: o cursor devolve um dicionário

Como as funções de consulta usam `conexao.cursor(dictionary=True)`, cada linha chega assim:

```python
{'id': 1, 'isbn': '9788500000001', 'titulo': 'Dom Casmurro', 'autor': 'Machado de Assis',
 'ano_publicacao': 1899, 'preco': Decimal('29.90'), 'exemplares': 3}
```

As chaves são os **nomes das colunas** da tabela. Sem o `dictionary=True`, a mesma linha viria como uma tupla, e você teria que lembrar que o título é a posição `[2]`, o preço é a `[5]` e assim por diante.

#### Etapa 2: a classe `Livro` (dataclass)

No início do arquivo está a classe que representa um livro no programa:

```python
from dataclasses import dataclass

@dataclass
class Livro:
    id: int
    isbn: str
    titulo: str
    autor: str
    ano_publicacao: int
    preco: Decimal
    exemplares: int
```

O **`@dataclass`** é um atalho do Python para classes que servem principalmente para guardar dados. Você só lista os campos e seus tipos, e o Python cria sozinho:

- o `__init__`, para criar um livro com `Livro(id=1, isbn="...", titulo="...", ...)`;
- uma representação legível, usada pelo `print(livro)`: `Livro(id=1, isbn='9788500000001', titulo='Dom Casmurro', ...)`;
- a comparação `==` entre dois livros, campo a campo.

Sem o `@dataclass`, você teria que escrever o `__init__` à mão, com um `self.titulo = titulo` para cada campo.

#### Etapa 3: do dicionário para o objeto

```python
def linha_para_livro(linha: RowType | dict[str, RowItemType]) -> Livro:
    dados = cast(dict[str, Any], linha)
    return Livro(**dados)
```

O **`**dados`** "abre" o dicionário e passa cada chave como um argumento com nome. Ou seja, `Livro(\*\*dados)` é o mesmo que:

```python
Livro(id=1, isbn='9788500000001', titulo='Dom Casmurro', autor='Machado de Assis',
      ano_publicacao=1899, preco=Decimal('29.90'), exemplares=3)
```

Por isso **os campos da classe têm exatamente os mesmos nomes das colunas**. Cada valor vai para o campo certo pelo nome, e a ordem das colunas na tabela não importa. O `cast` está explicado na [seção 7.9](#79-tipos-declarados-type-hints).

Repare que aqui usamos `id` como nome de campo, mesmo sendo também o nome de uma função do Python (`id(objeto)`). Como **atributo**, `livro.id` não esconde a função `id()`, então não há problema. Só evite criar uma **variável** solta chamada `id`.

`buscar_um` e `buscar_todos` usam essa conversão:

```python
def buscar_um(c: MySQLCursorAbstract) -> Livro | None:
    linha = c.fetchone()
    if linha is None:
        return None
    return linha_para_livro(linha)


def buscar_todos(c: MySQLCursorAbstract) -> list[Livro]:
    return [linha_para_livro(linha) for linha in c.fetchall()]
```

O `[... for linha in ...]` é uma **list comprehension**: cria uma lista nova aplicando `linha_para_livro` a cada linha. É o mesmo que:

```python
livros = []
for linha in c.fetchall():
    livros.append(linha_para_livro(linha))
return livros
```

#### Usando o objeto

Com um `Livro` em mãos, cada informação é acessada pelo nome, com ponto:

```python
def mostrar_livro(livro: Livro) -> None:
    print("-" * 30)
    print("ID:", livro.id)
    print("Título:", livro.titulo)
    print(f"Preço: R$ {livro.preco:.2f}")
    ...
```

`livro.titulo` diz muito mais do que `linha[2]`. E, ao digitar `livro.`, o editor já sugere os campos disponíveis.

### 7.5 Nunca monte o SQL concatenando texto ⚠️

Para colocar valores digitados pelo usuário em um comando SQL, **use `%s` e passe os valores separados**, em uma tupla:

```python
# ✅ CERTO: o driver trata o valor com segurança
c.execute("select * from livro where isbn = %s", (isbn,))

# ❌ ERRADO: vulnerável a SQL Injection
c.execute(f"select * from livro where isbn = '{isbn}'")
```

Na forma errada, se alguém digitar `' or '1'='1` no lugar do ISBN, o comando passa a retornar **todos** os livros. Com `%s`, o driver trata o valor sempre como texto, e nunca como parte do SQL. Experimente digitar isso na opção 5: o programa responde "ISBN não encontrado!".

Repare na vírgula em `(isbn,)`: é ela que transforma o valor em uma tupla de um elemento. Sem a vírgula, `(isbn)` é só o valor entre parênteses.

Na busca por título, o padrão do `like` é montado no Python e **também** é passado como parâmetro:

```python
c.execute("select * from livro where titulo like %s", (f"%{trecho}%",))
```

O `%` de dentro do valor é o curinga do `like` ("qualquer coisa antes e depois"). Isso é diferente do `%s` do comando, que marca onde o valor entra.

### 7.6 Preço com `Decimal`, e não `float`

O tipo `float` guarda números de forma aproximada. Teste no Python:

```python
>>> 0.1 + 0.2
0.30000000000000004
```

Para dinheiro isso é inaceitável. Por isso a coluna é `decimal(8,2)` no MySQL, e no Python usamos `Decimal`, que guarda o valor exato:

```python
preco = Decimal(input("Preço (ex.: 39.90): ").replace(",", "."))
```

O `.replace(",", ".")` permite digitar `39,90` ou `39.90`. Quando o MySQL devolve o preço, ele já chega como `Decimal('29.90')`, e o `f"R$ {livro.preco:.2f}"` formata com duas casas.

### 7.7 Alterando dados: `commit()` e `rowcount`

O empréstimo diminui o número de exemplares **direto no SQL**:

```python
def emprestar_livro() -> None:
    isbn = input("ISBN do livro a emprestar: ")

    with conectar() as conexao, conexao.cursor() as c:
        c.execute(
            "update livro set exemplares = exemplares - 1 where isbn = %s and exemplares > 0",
            (isbn,),
        )
        conexao.commit()

        if c.rowcount == 1:
            print("Empréstimo registrado!")
        else:
            print("Não foi possível emprestar: ISBN não encontrado ou sem exemplares disponíveis.")
```

- **`exemplares = exemplares - 1`** faz a conta dentro do banco. Isso é mais seguro do que ler o valor, subtrair no Python e gravar de volta: se duas pessoas emprestassem o mesmo livro ao mesmo tempo, uma das subtrações poderia se perder.
- **`and exemplares > 0`** impede que o número fique negativo. Se não há exemplar, o `where` não encontra a linha e nada é alterado.
- **`c.rowcount`** diz quantas linhas foram alteradas: 1 se deu certo, 0 se o ISBN não existe ou não havia exemplar.
- **`conexao.commit()`** ⚠️: o `mysql-connector` abre uma **transação** automaticamente. `insert`, `update` e `delete` só ficam gravados de verdade depois do `commit()`. Se a conexão fechar sem ele, as alterações são **descartadas**. O `with` **não** faz commit sozinho.

### 7.8 Lendo os dados antes de conectar

Repare que as funções leem tudo com `input()` **antes** do `with conectar()`. Se a pessoa digitar letras no ano ou no preço, o erro acontece antes de abrir a conexão, sem ocupar o banco à toa.

### 7.9 Tipos declarados (type hints)

Todas as funções do `biblioteca.py` declaram o tipo de cada parâmetro e o tipo do valor que devolvem:

```python
def mostrar_livros(livros: list[Livro]) -> None:
```

- `livros: list[Livro]`: o parâmetro `livros` é uma lista de `Livro`.
- `-> None`: a função não devolve nenhum valor.

O Python **não** verifica esses tipos quando o programa roda. Quem verifica é o **editor**: o VS Code, com a extensão Pylance, sublinha em vermelho quando você passa um valor do tipo errado para uma função. Assim muitos erros aparecem enquanto você digita, antes de executar o programa. Os tipos também servem de documentação: só de ler `def buscar_um(c: MySQLCursorAbstract) -> Livro | None`, você já sabe que a função recebe um cursor e devolve um livro ou `None`.

#### Ativando a verificação de tipos no VS Code ⚠️

A verificação de tipos do Pylance vem **desligada** por padrão. Para ligar:

1. Instale a extensão **Python**, da Microsoft. Ela já inclui o Pylance.
2. Abra as configurações (`Ctrl+,` no Windows/Linux, `Cmd+,` no macOS) e procure por **Type Checking Mode**.
3. Em **Python › Analysis: Type Checking Mode**, escolha **`standard`**.

Ou, se preferir editar o `settings.json` diretamente:

```json
"python.analysis.typeCheckingMode": "standard"
```

Para testar, troque temporariamente `mostrar_livro(livro)` por `mostrar_livro("Dom Casmurro")` no `consultar_por_isbn`. O editor deve sublinhar o argumento, avisando que um texto não é um `Livro`. Depois desfaça a troca.

#### Os tipos dos campos de `Livro`

Em um dataclass, o tipo de cada campo é obrigatório: `titulo: str`, `preco: Decimal` etc. Eles seguem os tipos das colunas no `create table`:

| Tipo no MySQL     | Tipo no Python |
| ----------------- | -------------- |
| `int`             | `int`          |
| `char`, `varchar` | `str`          |
| `decimal`         | `Decimal`      |

Por isso o editor sabe que `livro.preco` é um `Decimal` e que `livro.exemplares` é um `int`, e avisa se você tentar, por exemplo, somar um texto a `livro.exemplares`.

#### O `cast` em `linha_para_livro()`

A biblioteca `mysql-connector` não sabe quais colunas a sua tabela tem, nem se você criou o cursor com `dictionary=True`. Por isso ela declara que `fetchone()` e `fetchall()` devolvem linhas de um tipo **genérico**, "uma tupla **ou** um dicionário, com valores de qualquer tipo do MySQL", representado no parâmetro pelo tipo `RowType | dict[str, RowItemType]`. Se fizéssemos `Livro(**linha)` direto, o editor reclamaria: a linha poderia ser uma tupla, e os valores poderiam não ser `int`, `str` etc.

```python
def linha_para_livro(linha: RowType | dict[str, RowItemType]) -> Livro:
    dados = cast(dict[str, Any], linha)
    return Livro(**dados)
```

O `cast(tipo, valor)` diz ao editor "confie em mim: este valor é deste tipo". Aqui, ele afirma que a linha é um dicionário com chaves de texto (`dict[str, Any]`, em que `Any` quer dizer "qualquer tipo"). O `cast` **não converte nem confere nada**: quando o programa roda, ele só devolve o próprio valor. Quem converte de verdade é o `Livro(**dados)`.

A responsabilidade de acertar é sua, e há duas regras:

1. **Use `cursor(dictionary=True)`** em toda consulta cujo resultado vá virar `Livro`.
2. **Mantenha a classe `Livro` igual à tabela.** Se você adicionar uma coluna na tabela, adicione um campo com o mesmo nome na classe.

Se uma das regras for quebrada, o erro aparece assim que o programa roda (veja os erros `TypeError` na [seção 9](#9-problemas-comuns)), e não de forma silenciosa.

#### Os tipos usados no arquivo

| Tipo                                               | Onde aparece                        | Significado                                                                          |
| -------------------------------------------------- | ----------------------------------- | ------------------------------------------------------------------------------------ |
| `None`                                             | `-> None`                           | A função não devolve valor                                                           |
| `Livro`                                            | `linha_para_livro`, `mostrar_livro` | Um objeto da classe `Livro`                                                          |
| `Livro \| None`                                    | `buscar_um`                         | Um livro **ou** `None` (quando o `select` não encontra nada)                         |
| `list[Livro]`                                      | `buscar_todos`, `mostrar_livros`    | Uma lista de livros                                                                  |
| `PooledMySQLConnection \| MySQLConnectionAbstract` | `conectar`                          | Uma conexão com o MySQL. É o tipo que o próprio `mysql.connector.connect()` declara. |
| `MySQLCursorAbstract`                              | `buscar_um`, `buscar_todos`         | Um cursor do MySQL                                                                   |
| `RowType \| dict[str, RowItemType]`                | `linha_para_livro`                  | Uma linha de resultado, como o `mysql-connector` declara: tupla ou dicionário        |

> 💡 O `|` entre tipos significa "ou", como em `Livro | None`.

---

## 8. Comandos úteis do Docker Compose

Sempre de dentro da pasta do guia:

| Comando                       | O que faz                                                        |
| ----------------------------- | ---------------------------------------------------------------- |
| `docker compose up -d --wait` | Sobe o MySQL e espera ficar pronto                               |
| `docker compose ps`           | Mostra o estado do container                                     |
| `docker compose logs mysql`   | Mostra o log do MySQL (útil quando algo dá errado)               |
| `docker compose stop`         | Para o container, **mantendo** os dados                          |
| `docker compose start`        | Inicia de novo um container parado                               |
| `docker compose down`         | Para e **remove** o container. Os dados **continuam** no volume. |
| `docker compose down -v`      | Remove o container **e o volume**: **apaga todos os dados**      |

### Como "resetar" o banco

Os scripts da pasta `sql/` só rodam quando o volume está vazio. Se você alterou o `01_criar_tabelas.sql` ou quer voltar o banco aos três livros iniciais:

```sh
docker compose down -v
docker compose up -d --wait
```

---

## 9. Problemas comuns

### `Cannot connect to the Docker daemon` / `docker: command not found`

O Docker não está rodando. Abra o **Docker Desktop** e espere ele terminar de iniciar.

### `port is already allocated` / `ports are not available` / `address already in use`

Já existe algo usando a porta 3306, provavelmente um MySQL instalado no seu computador ou outro container. Você tem duas opções:

- **Parar o outro MySQL**, pelo serviço do sistema ou com `docker ps` e `docker stop <nome>`.
- **Usar outra porta.** No `docker-compose.yml`, troque para `"127.0.0.1:3307:3306"`. No `biblioteca.py`, acrescente `port=3307` na função `conectar()`:

  ```python
  return mysql.connector.connect(user="root", password="123456", host="127.0.0.1", port=3307, database="biblioteca")
  ```

### `Erro no banco de dados: 2003: Can't connect to MySQL server on '127.0.0.1:3306'`

O Python não encontrou o servidor. Verifique se:

- o container está rodando e `healthy` (`docker compose ps`);
- você esperou o MySQL terminar de iniciar (o `--wait` cuida disso);
- a porta em `conectar()` é a mesma do `docker-compose.yml`.

### `1045: Access denied for user 'root'`

A senha está errada. Atenção: se você **mudou** `MYSQL_ROOT_PASSWORD` no compose **depois** de já ter subido o banco uma vez, a mudança não vale. A senha foi gravada no volume na primeira inicialização. Resete o banco com `docker compose down -v` ([seção 8](#como-resetar-o-banco)).

### `1049: Unknown database 'biblioteca'` ou `1146: Table 'biblioteca.livro' doesn't exist`

O script de inicialização não rodou, normalmente porque o volume já existia de antes ou porque o script tinha um erro. Veja o log com `docker compose logs mysql` e resete com `docker compose down -v`.

### Acentos aparecem como `Ã³`, `�` ou `?`

Confira se o `docker-compose.yml` tem a linha `LANG: C.UTF-8` em `environment` ([seção 3.1](#31-entendendo-o-docker-composeyml)). Sem ela, o cliente `mysql` do container lê e exibe os acentos com a codificação errada. Depois de corrigir, resete o banco ([seção 8](#como-resetar-o-banco)), porque os dados já gravados errados não se corrigem sozinhos.

### `1406: Data too long for column 'isbn'`

O ISBN tem mais de 13 caracteres. A coluna é `char(13)`.

### `TypeError: ... argument after ** must be a mapping, not tuple`

O cursor foi criado sem `dictionary=True`. Então a linha veio como tupla, e o `Livro(**dados)` precisa de um dicionário. Use `conexao.cursor(dictionary=True)` na consulta.

### `TypeError: Livro.__init__() got an unexpected keyword argument 'editora'`

O `select` devolveu uma coluna (no exemplo, `editora`) que não existe como campo na classe `Livro`. Isso acontece quando a tabela ganha uma coluna nova, ou quando a consulta inclui colunas extras. Adicione o campo na classe, com o mesmo nome e o tipo certo, ou ajuste o `select`.

### Versão errada do Python

O `python --version`, com o venv ativado, mostra uma versão diferente da 3.14. O venv foi criado com outro Python. Apague a pasta `.venv` e crie de novo, chamando o 3.14 explicitamente ([seção 5.1](#51-criar-um-ambiente-virtual)). Se o comando `python3.14` não existir, instale o Python 3.14 pelo [site oficial](https://www.python.org/downloads/). No Windows, se o `py -3.14` não funcionar, rode `py install 3.14` ([seção 1](#instalando-o-python-314-no-windows)).

### `ModuleNotFoundError: No module named 'mysql'`

A biblioteca não está instalada **no Python que você está usando**. Ative o venv ([seção 5.1](#51-criar-um-ambiente-virtual)) e rode `pip install -r requirements.txt`. No VS Code, confira se o interpretador selecionado (canto inferior direito) é o da pasta `.venv`.

---

## 10. Desafios

Em todos eles, declare os tipos das funções que você criar, como no resto do arquivo ([seção 7.9](#79-tipos-declarados-type-hints)).

> 💡 **Dica para consultas que não viram `Livro`** (desafios 1 e 4): o editor reclama de `linha[0]` no resultado do `fetchone()`, pelo mesmo motivo explicado na seção 7.9 (o driver declara a linha como "tupla **ou** dicionário"). Em vez de usar índices, confira se veio resultado e **desempacote** a linha em variáveis:
>
> ```python
> c.execute("select count(*), sum(exemplares) from livro")
> linha = c.fetchone()
> if linha:
>     titulos, exemplares = linha
>     print("Títulos:", titulos)
> ```

1. **Contar livros:** crie a opção `9 - Total de livros`, que mostra quantos títulos existem e a soma dos exemplares (`select count(*), sum(exemplares) from livro`). Dica: use `fetchone()`.
2. **Confirmar exclusão:** na opção 8, mostre os dados do livro e pergunte `Confirma a exclusão? (s/n)` antes de apagar.
3. **Alterar preço:** crie uma opção que altere o preço de um livro pelo ISBN, mostrando o preço antigo e o novo.
4. **Livros por autor:** crie uma opção que mostre cada autor e quantos livros ele tem (`group by autor`).
5. **Validar o ISBN:** antes de cadastrar, verifique no Python se o ISBN tem exatamente 13 dígitos (`len(isbn) == 13 and isbn.isdigit()`). Se não tiver, mostre uma mensagem e não acesse o banco.
6. **Método na classe:** adicione à classe `Livro` um método `def disponivel(self) -> bool:`, que devolve `True` se houver exemplares. Use esse método no `mostrar_livro` para imprimir "Disponível" ou "Indisponível".
7. **Tabela de empréstimos:** crie `sql/02_criar_emprestimo.sql` com uma tabela `emprestimo` (id, id do livro como **chave estrangeira**, nome de quem pegou, data). Resete o banco e faça a opção 6 também registrar o empréstimo nessa tabela.
