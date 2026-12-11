from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, cast

import mysql.connector
from mysql.connector.abstracts import MySQLConnectionAbstract, MySQLCursorAbstract
from mysql.connector.pooling import PooledMySQLConnection
from mysql.connector.types import RowItemType, RowType


# Um livro da tabela livro. Os nomes dos campos são iguais aos nomes das colunas.
@dataclass
class Livro:
    id: int
    isbn: str
    titulo: str
    autor: str
    ano_publicacao: int
    preco: Decimal
    exemplares: int


def conectar() -> PooledMySQLConnection | MySQLConnectionAbstract:
    return mysql.connector.connect(user="root", password="123456", host="127.0.0.1", database="biblioteca")


# Converte uma linha vinda de um cursor(dictionary=True) em um Livro.
# O driver declara a linha com um tipo genérico; o cast afirma que ela é
# um dicionário cujas chaves são os nomes das colunas.
def linha_para_livro(linha: RowType | dict[str, RowItemType]) -> Livro:
    dados = cast(dict[str, Any], linha)
    return Livro(**dados)


def buscar_um(c: MySQLCursorAbstract) -> Livro | None:
    linha = c.fetchone()
    if linha is None:
        return None
    return linha_para_livro(linha)


def buscar_todos(c: MySQLCursorAbstract) -> list[Livro]:
    return [linha_para_livro(linha) for linha in c.fetchall()]


def mostrar_livro(livro: Livro) -> None:
    print("-" * 30)
    print("ID:", livro.id)
    print("ISBN:", livro.isbn)
    print("Título:", livro.titulo)
    print("Autor:", livro.autor)
    print("Ano:", livro.ano_publicacao)
    print(f"Preço: R$ {livro.preco:.2f}")
    print("Exemplares:", livro.exemplares)


def mostrar_livros(livros: list[Livro]) -> None:
    for livro in livros:
        mostrar_livro(livro)
    print(f"\n{len(livros)} livro(s) encontrado(s).")


def cadastrar_livro() -> None:
    isbn = input("ISBN (13 dígitos): ")
    titulo = input("Título: ")
    autor = input("Autor: ")
    ano = int(input("Ano de publicação: "))
    preco = Decimal(input("Preço (ex.: 39.90): ").replace(",", "."))
    exemplares = int(input("Quantidade de exemplares: "))

    with conectar() as conexao, conexao.cursor() as c:
        c.execute(
            "insert into livro (isbn, titulo, autor, ano_publicacao, preco, exemplares) "
            "values (%s, %s, %s, %s, %s, %s)",
            (isbn, titulo, autor, ano, preco, exemplares),
        )
        conexao.commit()
        print("Livro cadastrado com o ID", c.lastrowid)


def listar_livros() -> None:
    with conectar() as conexao, conexao.cursor(dictionary=True) as c:
        c.execute("select * from livro order by titulo")
        mostrar_livros(buscar_todos(c))


def buscar_por_autor() -> None:
    autor = input("Nome do autor (exato): ")

    with conectar() as conexao, conexao.cursor(dictionary=True) as c:
        c.execute("select * from livro where autor = %s", (autor,))
        mostrar_livros(buscar_todos(c))


def buscar_por_titulo() -> None:
    trecho = input("Parte do título: ")

    with conectar() as conexao, conexao.cursor(dictionary=True) as c:
        c.execute("select * from livro where titulo like %s", (f"%{trecho}%",))
        mostrar_livros(buscar_todos(c))


def consultar_por_isbn() -> None:
    isbn = input("ISBN: ")

    with conectar() as conexao, conexao.cursor(dictionary=True) as c:
        c.execute("select * from livro where isbn = %s", (isbn,))
        livro = buscar_um(c)

        if livro:
            mostrar_livro(livro)
        else:
            print("ISBN não encontrado!")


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


def devolver_livro() -> None:
    isbn = input("ISBN do livro devolvido: ")

    with conectar() as conexao, conexao.cursor() as c:
        c.execute("update livro set exemplares = exemplares + 1 where isbn = %s", (isbn,))
        conexao.commit()

        if c.rowcount == 1:
            print("Devolução registrada!")
        else:
            print("ISBN não encontrado!")


def excluir_livro() -> None:
    isbn = input("ISBN do livro a excluir: ")

    with conectar() as conexao, conexao.cursor() as c:
        c.execute("delete from livro where isbn = %s", (isbn,))
        conexao.commit()

        if c.rowcount == 1:
            print("Livro excluído!")
        else:
            print("ISBN não encontrado!")


def mostrar_menu() -> None:
    print()
    print("====== BIBLIOTECA ======")
    print("1 - Cadastrar livro")
    print("2 - Listar todos os livros")
    print("3 - Buscar por autor")
    print("4 - Buscar por parte do título")
    print("5 - Consultar por ISBN")
    print("6 - Emprestar livro")
    print("7 - Devolver livro")
    print("8 - Excluir livro")
    print("0 - Sair")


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
            elif opcao == "3":
                buscar_por_autor()
            elif opcao == "4":
                buscar_por_titulo()
            elif opcao == "5":
                consultar_por_isbn()
            elif opcao == "6":
                emprestar_livro()
            elif opcao == "7":
                devolver_livro()
            elif opcao == "8":
                excluir_livro()
            elif opcao == "0":
                print("Até logo!")
                break
            else:
                print("Opção inválida! Escolha um número do menu.")
        except mysql.connector.Error as e:
            print("Erro no banco de dados:", e)
        except (ValueError, InvalidOperation):
            print("Valor inválido! Digite apenas números onde for pedido.")


if __name__ == "__main__":
    main()
