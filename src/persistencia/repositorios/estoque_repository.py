class EstoqueRepository:
    def listar(self, conexao, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM estoque ORDER BY id" +
                (" FOR UPDATE" if bloquear else "")
            )
            return cursor.fetchall()
        finally:
            cursor.close()

    def buscar_nome(self, conexao, nome: str, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM estoque WHERE LOWER(nome) = LOWER(%s)" +
                (" FOR UPDATE" if bloquear else ""),
                (nome,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def buscar_id(self, conexao, item_id: int, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM estoque WHERE id = %s" +
                (" FOR UPDATE" if bloquear else ""),
                (item_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def atualizar_quantidade(self, conexao, item_id: int, quantidade: int):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE estoque SET quantidade = %s, alerta = (%s <= limite_alerta) "
                "WHERE id = %s",
                (quantidade, quantidade, item_id),
            )
        finally:
            cursor.close()

    def reabastecer(self, conexao, item_id: int, quantidade: int):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE estoque SET quantidade = quantidade + %s, "
                "alerta = (quantidade <= limite_alerta) WHERE id = %s",
                (quantidade, item_id),
            )
        finally:
            cursor.close()
