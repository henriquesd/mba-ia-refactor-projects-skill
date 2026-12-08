"""Relatório de vendas e regra de desconto por faturamento."""

# (faturamento mínimo exclusivo, taxa de desconto), do maior para o menor
FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))


def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in FAIXAS_DESCONTO if faturamento > minimo), 0)


def vendas(db):
    por_status = {
        row["status"]: (row["quantidade"], row["soma"] or 0)
        for row in db.execute("SELECT status, COUNT(*) AS quantidade, SUM(total) AS soma FROM pedidos GROUP BY status")
    }
    total_pedidos = sum(qtd for qtd, _ in por_status.values())
    faturamento = sum(soma for _, soma in por_status.values())
    desconto = calcular_desconto(faturamento)

    def contar(status):
        return por_status.get(status, (0, 0))[0]

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": contar("pendente"),
        "pedidos_aprovados": contar("aprovado"),
        "pedidos_cancelados": contar("cancelado"),
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
