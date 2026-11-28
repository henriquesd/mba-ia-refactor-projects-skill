from src.models.pedido import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE

# (faturamento mínimo, taxa de desconto), from the highest tier down.
DESCONTO_POR_FATURAMENTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))


def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in DESCONTO_POR_FATURAMENTO if faturamento > minimo), 0)


def vendas(db):
    resumo = db.execute("SELECT COUNT(*) AS pedidos, COALESCE(SUM(total), 0) AS faturamento FROM pedidos").fetchone()
    total_pedidos, faturamento = resumo["pedidos"], resumo["faturamento"]
    por_status = {
        row["status"]: row["quantidade"]
        for row in db.execute("SELECT status, COUNT(*) AS quantidade FROM pedidos GROUP BY status")
    }
    desconto = calcular_desconto(faturamento)

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": por_status.get(STATUS_PENDENTE, 0),
        "pedidos_aprovados": por_status.get(STATUS_APROVADO, 0),
        "pedidos_cancelados": por_status.get(STATUS_CANCELADO, 0),
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
