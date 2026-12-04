class MaquinaRepository:
    def buscar(self, conexao, bloquear: bool = False):
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT * FROM maquina WHERE id = 1" +
                (" FOR UPDATE" if bloquear else "")
            )
            return cursor.fetchone()
        finally:
            cursor.close()

    def atualizar_estado(self, conexao, estado: str, preparos: int | None = None):
        cursor = conexao.cursor()
        try:
            if preparos is None:
                cursor.execute(
                    "UPDATE maquina SET estado = %s WHERE id = 1", (estado,)
                )
            else:
                cursor.execute(
                    "UPDATE maquina SET estado = %s, "
                    "preparos_desde_limpeza = %s WHERE id = 1",
                    (estado, preparos),
                )
        finally:
            cursor.close()

    def atualizar_credito(self, conexao, credito):
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "UPDATE maquina SET credito = %s WHERE id = 1", (credito,)
            )
        finally:
            cursor.close()
