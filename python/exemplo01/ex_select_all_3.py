import mysql.connector

with (
    mysql.connector.connect(
        user="root", password="123456", host="127.0.0.1", database="exemplo01"
    ) as conexao,
    conexao.cursor() as c,
):
    nome_entrada = input("Digite o nome: ")

    c.execute("select * from pessoa where nome like %s", (f"%{nome_entrada}%",))
    tabela = c.fetchall()

    for linha in tabela:
        id_pessoa, cpf, rg, nome = linha
        print("-" * 20)
        print("ID:", id_pessoa)
        print("CPF:", cpf)
        print("RG:", rg)
        print("Nome:", nome)
