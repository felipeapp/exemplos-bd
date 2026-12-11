-- Executado automaticamente pelo MySQL na PRIMEIRA vez que o container sobe
-- (quando o volume de dados ainda está vazio).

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

-- ISBNs fictícios, fáceis de digitar nos testes.
insert into livro (isbn, titulo, autor, ano_publicacao, preco, exemplares) values
    ('9788500000001', 'Dom Casmurro', 'Machado de Assis', 1899, 29.90, 3),
    ('9788500000002', 'Memórias Póstumas de Brás Cubas', 'Machado de Assis', 1881, 34.50, 2),
    ('9788500000003', 'Vidas Secas', 'Graciliano Ramos', 1938, 39.90, 1);
