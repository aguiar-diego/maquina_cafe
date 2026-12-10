class CardapioRepository:
    def listar(self, conexao):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM cardapio ORDER BY id")
            return cursor.fetchall()
        finally:
            cursor.close()

    def buscar(self, conexao, produto_id: int, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM cardapio WHERE id = %s"
                + (" FOR UPDATE" if bloquear else ""),
                (produto_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def atualizar_preco(self, conexao, produto_id: int, preco):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE cardapio SET preco = %s WHERE id = %s",
                (preco, produto_id),
            )
            return cursor.rowcount > 0
        finally:
            cursor.close()
