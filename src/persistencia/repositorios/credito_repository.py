class CreditoRepository:
    def registrar(self, conexao, tipo: str, valor):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "INSERT INTO movimentos_credito (tipo, valor) VALUES (%s, %s)",
                (tipo, valor),
            )
        finally:
            cursor.close()

    def listar(self, conexao):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, tipo, valor, data_hora FROM movimentos_credito "
                "ORDER BY id DESC LIMIT 100"
            )
            return cursor.fetchall()
        finally:
            cursor.close()
