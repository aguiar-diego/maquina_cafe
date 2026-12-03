from negocio.modelos.bebida import Bebida


class CardapioRepository:

    def __init__(self, pool):
        self.pool = pool

    def listar_bebidas(self) -> list[Bebida]:
        conexao = self.pool.get_connection()
        cursor = conexao.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT
                    id,
                    nome,
                    preco,
                    tempo_preparo_s,
                    agua_ml,
                    cafe_g,
                    leite_ml,
                    chocolate_g
                FROM cardapio
                ORDER BY id
            """)

            registros = cursor.fetchall()

            return [Bebida(**registro) for registro in registros]

        finally:
            cursor.close()
            conexao.close()

    def buscar_por_id(self, bebida_id: int) -> Bebida | None:
        conexao = self.pool.get_connection()
        cursor = conexao.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT * FROM cardapio WHERE id = %s",
                (bebida_id,)
            )

            registro = cursor.fetchone()

            return Bebida(**registro) if registro else None

        finally:
            cursor.close()
            conexao.close()

    def atualizar_preco(self, bebida_id: int, novo_preco) -> bool:
        conexao = self.pool.get_connection()
        cursor = conexao.cursor()

        try:
            cursor.execute(
                """
                UPDATE cardapio
                SET preco = %s
                WHERE id = %s
                """,
                (novo_preco, bebida_id)
            )

            conexao.commit()

            return cursor.rowcount > 0

        except Exception:
            conexao.rollback()
            raise

        finally:
            cursor.close()
            conexao.close()