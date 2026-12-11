import mysql.connector

with (
    mysql.connector.connect(
        user="root", password="123456", host="127.0.0.1", database="exemplo01"
    ) as conexao,
    conexao.cursor() as c,
):
    cpf_entrada = input("Digite o CPF: ")

    c.execute("select * from pessoa where cpf = %s", (cpf_entrada,))
    linha = c.fetchone()

    if linha:
        id_pessoa, cpf, rg, nome = linha
        print("-" * 20)
        print("ID:", id_pessoa)
        print("CPF:", cpf)
        print("RG:", rg)
        print("Nome:", nome)
    else:
        print("CPF não encontrado!")
