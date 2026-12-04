CREATE TABLE IF NOT EXISTS Produtos (
    id_produto INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    quantidade REAL NOT NULL CHECK (quantidade >= 0),
    unidade TEXT NOT NULL,
    data_validade TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Aproveitamentos (
    id_aproveitamento INTEGER PRIMARY KEY AUTOINCREMENT,
    id_produto INTEGER NOT NULL,
    quantidade REAL NOT NULL CHECK (quantidade > 0),
    data_aproveitamento TEXT NOT NULL,
    descricao TEXT,
    FOREIGN KEY (id_produto) REFERENCES Produtos (id_produto)
);

CREATE TABLE IF NOT EXISTS Usuarios (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_usuario TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL
);
