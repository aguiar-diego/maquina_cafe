import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

try:
    from ...persistencia.conexao import transacao
    from ...persistencia.repositorios.cardapio_repository import CardapioRepository
    from ...persistencia.repositorios.credito_repository import CreditoRepository
    from ...persistencia.repositorios.estoque_repository import EstoqueRepository
    from ...persistencia.repositorios.maquina_repository import MaquinaRepository
    from ...persistencia.repositorios.pedidos_repository import PedidosRepository
    from ..erros import (
        CapacidadeExcedida,
        CreditoInsuficiente,
        EstoqueInsuficiente,
        MaquinaIndisponivel,
        PedidoNaoCancelavel,
        RecursoNaoEncontrado,
        TransicaoInvalida,
    )
    from ..estados.aguardando_limpeza import AguardandoLimpeza
    from ..estados.manutencao import Manutencao
    from ..estados.preparando import Preparando
    from ..estados.pronta import Pronta
except ImportError:
    from persistencia.conexao import transacao
    from persistencia.repositorios.cardapio_repository import CardapioRepository
    from persistencia.repositorios.credito_repository import CreditoRepository
    from persistencia.repositorios.estoque_repository import EstoqueRepository
    from persistencia.repositorios.maquina_repository import MaquinaRepository
    from persistencia.repositorios.pedidos_repository import PedidosRepository
    from negocio.erros import (
        CapacidadeExcedida,
        CreditoInsuficiente,
        EstoqueInsuficiente,
        MaquinaIndisponivel,
        PedidoNaoCancelavel,
        RecursoNaoEncontrado,
        TransicaoInvalida,
    )
    from negocio.estados.aguardando_limpeza import AguardandoLimpeza
    from negocio.estados.manutencao import Manutencao
    from negocio.estados.preparando import Preparando
    from negocio.estados.pronta import Pronta


ESTADOS = {
    "PRONTA": Pronta,
    "PREPARANDO": Preparando,
    "AGUARDANDO_LIMPEZA": AguardandoLimpeza,
    "MANUTENCAO": Manutencao,
}
DENOMINACOES = {
    Decimal("0.50"), Decimal("1.00"), Decimal("2.00"),
    Decimal("5.00"), Decimal("10.00"), Decimal("20.00"),
}
LIMITE_CREDITO = Decimal("50.00")


def _normalizar(texto: str) -> str:
    return "".join(
        letra for letra in unicodedata.normalize("NFKD", texto.casefold())
        if not unicodedata.combining(letra)
    )


def _estado(nome: str):
    estado = ESTADOS.get(nome)
    if estado is None:
        raise TransicaoInvalida("A máquina está em um estado persistido desconhecido.")
    return estado()


class CafeService:
    def __init__(self, pool):
        self.pool = pool
        self.cardapio = CardapioRepository()
        self.estoque = EstoqueRepository()
        self.maquina = MaquinaRepository()
        self.pedidos = PedidosRepository()
        self.credito = CreditoRepository()

    def _reconciliar(self, conexao):
        maquina = self.maquina.buscar(conexao, bloquear=True)
        if maquina is None:
            raise RuntimeError("A máquina principal não foi inicializada.")
        if maquina["estado"] != "PREPARANDO":
            return maquina

        pedido = self.pedidos.pedido_em_preparo(conexao, bloquear=True)
        if pedido is None:
            self.maquina.atualizar_estado(conexao, "PRONTA")
            maquina["estado"] = "PRONTA"
            return maquina

        cursor = conexao.cursor()
        try:
            cursor.execute("SELECT NOW()")
            agora = cursor.fetchone()[0]
        finally:
            cursor.close()
        if pedido["previsao_termino"] > agora:
            return maquina

        self.pedidos.concluir(conexao, pedido["id"])
        preparos = maquina["preparos_desde_limpeza"] + 1
        estado = "AGUARDANDO_LIMPEZA" if preparos >= 30 else "PRONTA"
        self.maquina.atualizar_estado(conexao, estado, preparos)
        maquina.update(estado=estado, preparos_desde_limpeza=preparos)
        return maquina

    def _maquina_resposta(self, maquina):
        return {
            "id": maquina["id"],
            "credito": maquina["credito"],
            "estado": maquina["estado"],
            "preparos_desde_limpeza": maquina["preparos_desde_limpeza"],
        }

    def _estoque_disponivel(self, conexao):
        itens = self.estoque.listar(conexao)
        return {_normalizar(item["nome"]): item for item in itens}

    def listar_produtos(self):
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            produtos = self.cardapio.listar(conexao)
            estoque = self._estoque_disponivel(conexao)
            saida = []
            for produto in produtos:
                requisitos = {
                    "agua": produto["agua_ml"],
                    "cafe": produto["cafe_g"],
                    "leite": produto["leite_ml"],
                    "chocolate": produto["chocolate_g"],
                    "copos": 1,
                }
                faltantes = [
                    insumo for insumo, quantidade in requisitos.items()
                    if quantidade and (
                        insumo not in estoque
                        or estoque[insumo]["quantidade"] < quantidade
                    )
                ]
                produto["disponivel"] = not faltantes
                produto["insumos_indisponiveis"] = faltantes
                saida.append(produto)
            return saida

    def alterar_preco(self, produto_id: int, novo_preco: Decimal):
        try:
            preco = Decimal(str(novo_preco))
        except (InvalidOperation, ValueError):
            raise ValueError("Preço inválido.")
        if (
            not preco.is_finite()
            or preco <= 0
            or preco > Decimal("99999999.99")
            or preco * Decimal("100") != (preco * Decimal("100")).to_integral_value()
        ):
            raise ValueError(
                "O preço deve ser positivo, caber no banco e ter no máximo duas casas decimais."
            )
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            if self.cardapio.buscar(conexao, produto_id, bloquear=True) is None:
                raise RecursoNaoEncontrado("Produto não encontrado.")
            self.cardapio.atualizar_preco(conexao, produto_id, preco)
            return self.cardapio.buscar(conexao, produto_id)

    def listar_estoque(self):
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            return self.estoque.listar(conexao)

    def adicionar_credito(self, denominacao: Decimal):
        try:
            valor = Decimal(str(denominacao))
        except (InvalidOperation, ValueError):
            raise ValueError("Denominação inválida.")
        if valor not in DENOMINACOES:
            raise ValueError("Denominação de moeda/cédula não aceita.")
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            novo_credito = maquina["credito"] + valor
            if novo_credito > LIMITE_CREDITO:
                raise ValueError("O crédito máximo permitido é R$ 50,00.")
            self.maquina.atualizar_credito(conexao, novo_credito)
            self.credito.registrar(conexao, "INSERCAO", valor)
            return {"credito": novo_credito}

    def devolver_credito(self):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            valor = maquina["credito"]
            if valor:
                self.maquina.atualizar_credito(conexao, Decimal("0.00"))
                self.credito.registrar(conexao, "DEVOLUCAO", valor)
            movimentos = self.credito.listar(conexao)
            return {"valor_devolvido": valor, "credito": Decimal("0.00"),
                    "movimentos": movimentos}

    def _requisitos(self, produto, acucar):
        return {
            "agua": produto["agua_ml"],
            "cafe": produto["cafe_g"],
            "leite": produto["leite_ml"],
            "chocolate": produto["chocolate_g"],
            "acucar": acucar * 5,
            "copos": 1,
        }

    def criar_pedido(self, produto_id: int, acucar: int):
        if not 0 <= acucar <= 3:
            raise ValueError("A quantidade de açúcar deve estar entre 0 e 3.")
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            _estado(maquina["estado"]).criar_pedido()
            produto = self.cardapio.buscar(conexao, produto_id, bloquear=True)
            if produto is None:
                raise RecursoNaoEncontrado("Produto não encontrado.")
            itens = self.estoque.listar(conexao, bloquear=True)
            por_nome = {_normalizar(item["nome"]): item for item in itens}
            requisitos = self._requisitos(produto, acucar)
            faltantes = [
                nome for nome, quantidade in requisitos.items()
                if quantidade and (
                    nome not in por_nome
                    or por_nome[nome]["quantidade"] < quantidade
                )
            ]
            if faltantes:
                raise EstoqueInsuficiente(
                    "Estoque insuficiente: " + ", ".join(faltantes) + "."
                )
            if maquina["credito"] < produto["preco"]:
                raise CreditoInsuficiente()

            for nome, quantidade in requisitos.items():
                if quantidade:
                    item = por_nome[nome]
                    self.estoque.atualizar_quantidade(
                        conexao, item["id"], item["quantidade"] - quantidade
                    )
            self.maquina.atualizar_credito(
                conexao, maquina["credito"] - produto["preco"]
            )
            self.credito.registrar(conexao, "PAGAMENTO", produto["preco"])
            pedido_id = self.pedidos.criar(conexao, produto, acucar)
            self.maquina.atualizar_estado(conexao, "PREPARANDO")
            return self.pedidos.buscar(conexao, pedido_id)

    def consultar_pedido(self, pedido_id: int):
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            pedido = self.pedidos.buscar(conexao, pedido_id)
            if pedido is None:
                raise RecursoNaoEncontrado("Pedido não encontrado.")
            return pedido

    def cancelar_pedido(self, pedido_id: int):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            pedido = self.pedidos.buscar(conexao, pedido_id, bloquear=True)
            if pedido is None:
                raise RecursoNaoEncontrado("Pedido não encontrado.")
            if pedido["status"] != "EM_PREPARO":
                raise PedidoNaoCancelavel()
            _estado(maquina["estado"]).cancelar_pedido()
            self.pedidos.cancelar(conexao, pedido_id)
            self.maquina.atualizar_estado(conexao, "PRONTA")
            # RN05: o estorno é integral. O limite de R$ 50 vale só para inserção (RN01).
            credito = maquina["credito"] + pedido["preco"]
            self.maquina.atualizar_credito(conexao, credito)
            self.credito.registrar(
                conexao,
                "DEVOLUCAO_PEDIDO",
                pedido["preco"],
            )
            return self.pedidos.buscar(conexao, pedido_id)

    def listar_pedidos(self):
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            return self.pedidos.listar(conexao)

    def consultar_maquina(self):
        with transacao(self.pool) as conexao:
            return self._maquina_resposta(self._reconciliar(conexao))

    def consultar_credito(self):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            return {
                "credito": maquina["credito"],
                "limite": LIMITE_CREDITO,
                "denominacoes_aceitas": sorted(DENOMINACOES),
                "movimentos": self.credito.listar(conexao),
            }

    def entrar_manutencao(self):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            estado = _estado(maquina["estado"]).entrar_manutencao()
            self.maquina.atualizar_estado(conexao, estado)
            return self._maquina_resposta({**maquina, "estado": estado})

    def sair_manutencao(self):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            estado_atual = _estado(maquina["estado"])
            limpeza_pendente = maquina["preparos_desde_limpeza"] >= 30
            estado = estado_atual.sair_manutencao(limpeza_pendente)
            self.maquina.atualizar_estado(conexao, estado)
            return self._maquina_resposta({**maquina, "estado": estado})

    def reabastecer(self, item_id: int, quantidade: int):
        if quantidade <= 0:
            raise ValueError("A quantidade de reabastecimento deve ser positiva.")
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            _estado(maquina["estado"]).reabastecer()
            item = self.estoque.buscar_id(conexao, item_id, bloquear=True)
            if item is None:
                raise RecursoNaoEncontrado("Item de estoque não encontrado.")
            if item["quantidade"] + quantidade > item["capacidade_maxima"]:
                raise CapacidadeExcedida()
            self.estoque.reabastecer(conexao, item_id, quantidade)
            return self.estoque.buscar_id(conexao, item_id)

    def registrar_limpeza(self):
        with transacao(self.pool) as conexao:
            maquina = self._reconciliar(conexao)
            _estado(maquina["estado"]).registrar_limpeza()
            self.maquina.atualizar_estado(conexao, "MANUTENCAO", 0)
            return self._maquina_resposta({
                **maquina, "estado": "MANUTENCAO",
                "preparos_desde_limpeza": 0,
            })

    def relatorio_vendas(self, inicio: date, fim: date):
        if fim < inicio:
            raise ValueError("A data final deve ser igual ou posterior à inicial.")
        with transacao(self.pool) as conexao:
            self._reconciliar(conexao)
            relatorio = self.pedidos.relatorio(conexao, inicio, fim)
            return {
                "inicio": inicio,
                "fim": fim,
                "quantidade_total": relatorio["quantidade"],
                "receita_total": relatorio["total"],
                "por_bebida": relatorio["por_bebida"],
            }
