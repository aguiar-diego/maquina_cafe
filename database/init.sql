CREATE DATABASE IF NOT EXISTS maquina_cafe
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE maquina_cafe;

CREATE TABLE IF NOT EXISTS cardapio (
  id INT NOT NULL AUTO_INCREMENT,
  nome VARCHAR(100) NOT NULL,
  preco DECIMAL(10,2) NOT NULL,
  tempo_preparo_s INT NOT NULL,
  agua_ml INT NOT NULL DEFAULT 0,
  cafe_g INT NOT NULL DEFAULT 0,
  leite_ml INT NOT NULL DEFAULT 0,
  chocolate_g INT NOT NULL DEFAULT 0,
  PRIMARY KEY (id)
  ,CONSTRAINT ck_cardapio_preco CHECK (preco > 0)
  ,CONSTRAINT ck_cardapio_tempo CHECK (tempo_preparo_s >= 0)
  ,CONSTRAINT ck_cardapio_insumos CHECK (
    agua_ml >= 0 AND cafe_g >= 0 AND leite_ml >= 0 AND chocolate_g >= 0
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS estoque (
  id INT NOT NULL AUTO_INCREMENT,
  nome VARCHAR(100) NOT NULL,
  quantidade INT NOT NULL DEFAULT 0,
  alerta TINYINT(1) NOT NULL DEFAULT 0,
  unidade VARCHAR(20) NOT NULL DEFAULT 'unidade',
  capacidade_maxima INT NOT NULL DEFAULT 1000,
  limite_alerta INT NOT NULL DEFAULT 10,
  PRIMARY KEY (id),
  UNIQUE KEY uq_estoque_nome (nome),
  CONSTRAINT ck_estoque_quantidade CHECK (quantidade >= 0),
  CONSTRAINT ck_estoque_capacidade CHECK (capacidade_maxima >= 0),
  CONSTRAINT ck_estoque_limite CHECK (limite_alerta >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS maquina (
  id INT NOT NULL,
  credito DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  estado VARCHAR(30) NOT NULL DEFAULT 'PRONTA',
  preparos_desde_limpeza INT NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  CONSTRAINT ck_maquina_credito CHECK (credito >= 0),
  CONSTRAINT ck_maquina_estado CHECK (
    estado IN ('PRONTA', 'PREPARANDO', 'AGUARDANDO_LIMPEZA', 'MANUTENCAO')
  ),
  CONSTRAINT ck_maquina_preparos CHECK (preparos_desde_limpeza >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pedidos (
  id INT NOT NULL AUTO_INCREMENT,
  produto_id INT NOT NULL,
  nome_produto VARCHAR(100) NOT NULL,
  quantidade_acucar INT NOT NULL DEFAULT 0,
  preco DECIMAL(10,2) NOT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'EM_PREPARO',
  data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  previsao_termino DATETIME DEFAULT NULL,
  data_conclusao DATETIME DEFAULT NULL,
  PRIMARY KEY (id),
  KEY ix_pedidos_status (status),
  KEY ix_pedidos_data_hora (data_hora),
  CONSTRAINT ck_pedidos_acucar CHECK (quantidade_acucar BETWEEN 0 AND 3),
  CONSTRAINT ck_pedidos_preco CHECK (preco >= 0),
  CONSTRAINT ck_pedidos_status CHECK (
    status IN ('EM_PREPARO', 'CONCLUIDO', 'CANCELADO')
  ),
  CONSTRAINT fk_pedidos_cardapio
    FOREIGN KEY (produto_id) REFERENCES cardapio(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS movimentos_credito (
  id BIGINT NOT NULL AUTO_INCREMENT,
  tipo VARCHAR(20) NOT NULL,
  valor DECIMAL(10,2) NOT NULL,
  data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_movimentos_credito_data (data_hora)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Additively migrate databases created by earlier versions of this project.
SET @schema_name = DATABASE();
SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.columns
   WHERE table_schema = @schema_name AND table_name = 'pedidos' AND column_name = 'data_conclusao') = 0,
  'ALTER TABLE pedidos ADD COLUMN data_conclusao DATETIME DEFAULT NULL',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.statistics
   WHERE table_schema = @schema_name AND table_name = 'pedidos'
     AND index_name = 'ix_pedidos_data_conclusao') = 0,
  'CREATE INDEX ix_pedidos_data_conclusao ON pedidos (data_conclusao)',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.columns
   WHERE table_schema = @schema_name AND table_name = 'estoque' AND column_name = 'unidade') = 0,
  'ALTER TABLE estoque ADD COLUMN unidade VARCHAR(20) NOT NULL DEFAULT ''unidade''',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.columns
   WHERE table_schema = @schema_name AND table_name = 'estoque' AND column_name = 'capacidade_maxima') = 0,
  'ALTER TABLE estoque ADD COLUMN capacidade_maxima INT NOT NULL DEFAULT 1000',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.columns
   WHERE table_schema = @schema_name AND table_name = 'estoque' AND column_name = 'limite_alerta') = 0,
  'ALTER TABLE estoque ADD COLUMN limite_alerta INT NOT NULL DEFAULT 10',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

SET @ddl = IF(
  (SELECT COUNT(*) FROM information_schema.statistics
   WHERE table_schema = @schema_name AND table_name = 'estoque'
     AND index_name = 'uq_estoque_nome') = 0,
  'CREATE UNIQUE INDEX uq_estoque_nome ON estoque (nome)',
  'SELECT 1'
);
PREPARE migration FROM @ddl; EXECUTE migration; DEALLOCATE PREPARE migration;

INSERT IGNORE INTO maquina (id, credito, estado, preparos_desde_limpeza)
VALUES (1, 0.00, 'PRONTA', 0);

INSERT IGNORE INTO estoque
  (nome, quantidade, alerta, unidade, capacidade_maxima, limite_alerta)
VALUES
  ('agua', 2000, 0, 'ml', 2000, 400),
  ('cafe', 500, 0, 'g', 500, 100),
  ('leite', 1000, 0, 'ml', 1000, 200),
  ('chocolate', 400, 0, 'g', 400, 80),
  ('acucar', 300, 0, 'g', 300, 60),
  ('copos', 50, 0, 'unidade', 50, 10);

-- Corrige um seed legado aditivo sem substituir consumos ou reabastecimentos atuais.
UPDATE estoque
SET quantidade = 2000, capacidade_maxima = 2000, limite_alerta = 400,
    unidade = 'ml', alerta = 0
WHERE nome = 'agua' AND quantidade = 0 AND capacidade_maxima = 20000;

UPDATE estoque
SET quantidade = 500, capacidade_maxima = 500, limite_alerta = 100,
    unidade = 'g', alerta = 0
WHERE nome = 'cafe' AND quantidade = 0 AND capacidade_maxima = 2000;

UPDATE estoque
SET quantidade = 1000, capacidade_maxima = 1000, limite_alerta = 200,
    unidade = 'ml', alerta = 0
WHERE nome = 'leite' AND quantidade = 0 AND capacidade_maxima = 10000;

UPDATE estoque
SET quantidade = 400, capacidade_maxima = 400, limite_alerta = 80,
    unidade = 'g', alerta = 0
WHERE nome = 'chocolate' AND quantidade = 0 AND capacidade_maxima = 2000;

UPDATE estoque
SET quantidade = 300, capacidade_maxima = 300, limite_alerta = 60,
    unidade = 'g', alerta = 0
WHERE nome = 'acucar' AND quantidade = 0 AND capacidade_maxima = 2000;

UPDATE estoque
SET quantidade = 50, capacidade_maxima = 50, limite_alerta = 10,
    unidade = 'unidade', alerta = 0
WHERE nome = 'copos' AND quantidade = 0 AND capacidade_maxima = 500;

INSERT IGNORE INTO cardapio
  (id, nome, preco, tempo_preparo_s, agua_ml, cafe_g, leite_ml, chocolate_g)
VALUES
  (1, 'cafe_expresso', 4.00, 5, 40, 8, 0, 0),
  (2, 'cafe_longo', 4.50, 8, 120, 8, 0, 0),
  (3, 'cafe_com_leite', 6.00, 10, 40, 8, 150, 0),
  (4, 'cappuccino', 6.50, 12, 40, 8, 100, 5),
  (5, 'chocolate_quente', 7.00, 12, 50, 0, 120, 30);
