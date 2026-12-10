class PedidosRepository:
    def listar(self, conexao):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM pedidos ORDER BY id DESC")
            return cursor.fetchall()
        finally:
            cursor.close()

    def buscar(self, conexao, pedido_id: int, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM pedidos WHERE id = %s"
                + (" FOR UPDATE" if bloquear else ""),
                (pedido_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def pedido_em_preparo(self, conexao, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM pedidos WHERE status = 'EM_PREPARO' "
                "ORDER BY id DESC LIMIT 1" + (" FOR UPDATE" if bloquear else "")
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def criar(self, conexao, produto, acucar: int):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "INSERT INTO pedidos "
                "(produto_id, nome_produto, quantidade_acucar, preco, status, "
                "data_hora, previsao_termino, data_conclusao) "
                "VALUES (%s, %s, %s, %s, 'EM_PREPARO', NOW(), "
                "DATE_ADD(NOW(), INTERVAL %s SECOND), NULL)",
                (
                    produto["id"],
                    produto["nome"],
                    acucar,
                    produto["preco"],
                    produto["tempo_preparo_s"],
                ),
            )
            return cursor.lastrowid
        finally:
            cursor.close()

    def concluir(self, conexao, pedido_id: int):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE pedidos SET status = 'CONCLUIDO', "
                "data_conclusao = NOW() "
                "WHERE id = %s AND status = 'EM_PREPARO'",
                (pedido_id,),
            )
        finally:
            cursor.close()

    def cancelar(self, conexao, pedido_id: int):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE pedidos SET status = 'CANCELADO' "
                "WHERE id = %s AND status = 'EM_PREPARO'",
                (pedido_id,),
            )
        finally:
            cursor.close()

    def relatorio(self, conexao, inicio, fim):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT COUNT(*) AS quantidade, "
                "COALESCE(SUM(preco), 0.00) AS total "
                "FROM pedidos WHERE status = 'CONCLUIDO' "
                "AND COALESCE(data_conclusao, data_hora) >= %s "
                "AND COALESCE(data_conclusao, data_hora) "
                "< DATE_ADD(%s, INTERVAL 1 DAY)",
                (inicio, fim),
            )
            totais = cursor.fetchone()
            cursor.execute(
                "SELECT nome_produto, COUNT(*) AS quantidade, "
                "COALESCE(SUM(preco), 0.00) AS receita "
                "FROM pedidos WHERE status = 'CONCLUIDO' "
                "AND COALESCE(data_conclusao, data_hora) >= %s "
                "AND COALESCE(data_conclusao, data_hora) "
                "< DATE_ADD(%s, INTERVAL 1 DAY) "
                "GROUP BY nome_produto ORDER BY nome_produto",
                (inicio, fim),
            )
            totais["por_bebida"] = cursor.fetchall()
            return totais
        finally:
            cursor.close()
