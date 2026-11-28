import argparse
import math
import os
import time
from collections import Counter
from fractions import Fraction

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator
from qiskit import transpile
from qiskit_aer import AerSimulator

from src.shor.shor import (
    build_order_finding_circuit,
    recover_order,
    factor_from_order
)


# Configura os casos pequenos utilizados na demonstração de fatorização do RSA.
EXPERIMENTS_DISPONIVEIS = [
    {"N": 15, "A": 7},
    {"N": 21, "A": 2}
]

N_COUNTING_QUBITS = 8
SHOTS = 2048
SEED = 42


# Cria um gráfico da distribuição das fases medidas para um módulo RSA.
def criar_grafico_distribuicao_fases(medicoes, numero, periodo, caminho):
    total_estados = 1 << N_COUNTING_QUBITS
    fases_medidas = medicoes["valor_decimal"].astype(int) / total_estados
    ocorrencias = medicoes["ocorrencias"].astype(int)

    figura, eixo = plt.subplots(figsize=(11, 4.8))
    eixo.bar(
        fases_medidas,
        ocorrencias,
        width=0.85 / total_estados,
        align="center",
        label="Medições"
    )

    # Assinala as fases ideais j/r associadas ao período recuperado.
    if periodo is not None and int(periodo) > 0:
        for indice in range(int(periodo)):
            eixo.axvline(
                indice / int(periodo),
                linestyle="--",
                linewidth=1,
                alpha=0.7,
                label="Fases ideais j/r" if indice == 0 else None
            )
        eixo.legend()

    eixo.set_title(f"Distribuição das fases medidas — N = {numero}")
    eixo.set_xlabel(f"Fase medida (valor / {total_estados})")
    eixo.set_ylabel(f"Número de medições (total: {SHOTS})")
    eixo.set_xlim(0, 1)
    eixo.set_xticks([0, 0.25, 0.50, 0.75, 1.00])
    eixo.set_xticklabels(["0,00", "0,25", "0,50", "0,75", "1,00"])
    eixo.set_ylim(bottom=0)
    eixo.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    eixo.set_axisbelow(True)
    eixo.grid(axis="y", alpha=0.3)

    figura.tight_layout()
    figura.savefig(caminho, dpi=160, bbox_inches="tight")
    plt.close(figura)


# Cria uma comparação dos recursos com escalas lineares independentes.
def criar_grafico_comparacao_recursos(resumo):
    etiquetas = [f"N = {int(numero)}" for numero in resumo["numero"]]
    metricas = [
        ("qubits", "Número de qubits", "Qubits"),
        ("profundidade", "Profundidade dos circuitos", "Profundidade"),
        ("operacoes", "Número de operações", "Operações")
    ]

    figura, eixos = plt.subplots(1, 3, figsize=(13, 4.6))

    for eixo, (coluna, titulo, etiqueta_y) in zip(eixos, metricas):
        valores = resumo[coluna].astype(int).tolist()
        barras = eixo.bar(etiquetas, valores)
        eixo.set_title(titulo)
        eixo.set_ylabel(etiqueta_y)
        eixo.set_ylim(0, max(valores) * 1.20)
        eixo.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        eixo.set_axisbelow(True)
        eixo.grid(axis="y", alpha=0.3)

        for barra, valor in zip(barras, valores):
            eixo.annotate(
                f"{valor:,}".replace(",", " "),
                (barra.get_x() + barra.get_width() / 2, barra.get_height()),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom"
            )

    figura.suptitle("Recursos computacionais dos circuitos de Shor")
    figura.tight_layout(rect=(0, 0.07, 1, 0.92))
    return figura


# Executa a experiência de Shor para o módulo selecionado.
def main():
    parser = argparse.ArgumentParser(
        description="Demonstração de fatorização com Shor sobre módulos RSA pequenos."
    )
    parser.add_argument(
        "--number",
        type=int,
        choices=(15, 21),
        default=None,
        help="Módulo a fatorizar. Sem esta opção, executa os dois exemplos."
    )
    args = parser.parse_args()

    if args.number is None:
        experiments = EXPERIMENTS_DISPONIVEIS
    else:
        experiments = [
            item for item in EXPERIMENTS_DISPONIVEIS
            if item["N"] == args.number
        ]

    os.makedirs("results", exist_ok=True)
    os.makedirs("plots", exist_ok=True)

    simulator = AerSimulator(method="statevector")
    measurement_results = []
    summary_results = []

    for experiment in experiments:
        numero = experiment["N"]
        base = experiment["A"]

        print("\n" + "=" * 55)
        print(f"DEMONSTRAÇÃO DE SHOR SOBRE O MÓDULO RSA N = {numero}")
        print(f"Base utilizada: a = {base}")
        print("=" * 55)

        if numero % 2 == 0:
            raise ValueError("O número deve ser ímpar.")
        if math.gcd(base, numero) != 1:
            raise ValueError("A base e o número devem ser coprimos.")

        # Construir o circuito de estimativa de fase.
        circuit = build_order_finding_circuit(
            modulus=numero,
            base=base,
            n_counting_qubits=N_COUNTING_QUBITS
        )

        # Preparar o circuito para o simulador.
        compiled_circuit = transpile(
            circuit,
            simulator,
            seed_transpiler=SEED
        )

        # Executar o circuito e medir o tempo de simulação.
        start_time = time.perf_counter()
        result = simulator.run(
            compiled_circuit,
            shots=SHOTS,
            seed_simulator=SEED
        ).result()
        execution_time = time.perf_counter() - start_time

        counts = result.get_counts(compiled_circuit)
        period_counts = Counter()
        factor_counts = Counter()

        print("\nDistribuição das fases medidas:")
        counts_by_state = {
            int(bitstring.replace(" ", ""), 2): count
            for bitstring, count in counts.items()
        }

        # Analisar todos os estados possíveis do registo de contagem.
        for measured_value in range(1 << N_COUNTING_QUBITS):
            count = counts_by_state.get(measured_value, 0)
            phase = Fraction(
                measured_value,
                1 << N_COUNTING_QUBITS
            ).limit_denominator(numero)

            order = recover_order(
                measured_value,
                N_COUNTING_QUBITS,
                base,
                numero
            )
            factors = factor_from_order(numero, base, order)

            if count > 0 and order is not None:
                period_counts[order] += count
            if count > 0 and factors is not None:
                factor_counts[factors] += count

            if count > 0:
                period_text = str(order) if order is not None else "Não encontrado"
                factors_text = str(factors) if factors is not None else "Não encontrados"
                print(
                    f"Estado: {measured_value:08b} | "
                    f"Fração: {phase} | "
                    f"Período: {period_text} | "
                    f"Fatores: {factors_text} | "
                    f"Ocorrências: {count}"
                )

            measurement_results.append({
                "numero": numero,
                "base": base,
                "estado_medido": f"{measured_value:08b}",
                "valor_decimal": measured_value,
                "fase": str(phase),
                "ocorrencias": count,
                "periodo": order,
                "fator_1": factors[0] if factors else None,
                "fator_2": factors[1] if factors else None
            })

        # Selecionar o período e os fatores mais frequentes.
        successful_shots = sum(factor_counts.values())

        if factor_counts:
            best_factors = factor_counts.most_common(1)[0][0]
            best_period = period_counts.most_common(1)[0][0]
            factor1, factor2 = best_factors
        else:
            best_factors = None
            best_period = None
            factor1 = None
            factor2 = None

        # Guardar apenas métricas do algoritmo quântico.
        summary = {
            "numero": numero,
            "base": base,
            "periodo": best_period,
            "fator_1": factor1,
            "fator_2": factor2,
            "medicoes": SHOTS,
            "medicoes_validas": successful_shots,
            "taxa_sucesso": successful_shots / SHOTS,
            "qubits": compiled_circuit.num_qubits,
            "profundidade": compiled_circuit.depth(),
            "operacoes": compiled_circuit.size(),
            "tempo_execucao_segundos": execution_time
        }
        summary_results.append(summary)

        print("\nResultados da fatorização:")
        print(f"Período: {best_period}")
        print(f"Fatores: {best_factors}")
        if best_factors:
            print(f"Verificação: {factor1} × {factor2} = {factor1 * factor2}")
        else:
            print("Não foi possível fatorizar o número nesta execução.")

        print(f"Medições que produziram fatores: {successful_shots}/{SHOTS}")
        print("\nMétricas do circuito:")
        print(f"Qubits: {compiled_circuit.num_qubits}")
        print(f"Profundidade: {compiled_circuit.depth()}")
        print(f"Operações: {compiled_circuit.size()}")
        print(f"Tempo de simulação: {execution_time:.4f} segundos")

    # Guardar os resultados individuais e consolidar os módulos já executados.
    summary_df_novo = pd.DataFrame(summary_results)
    measurements_df_novo = pd.DataFrame(measurement_results)

    colunas_resumo = [
        "numero", "base", "periodo", "fator_1", "fator_2",
        "medicoes", "medicoes_validas", "taxa_sucesso",
        "qubits", "profundidade", "operacoes", "tempo_execucao_segundos"
    ]
    colunas_medicoes = [
        "numero", "base", "estado_medido", "valor_decimal", "fase",
        "ocorrencias", "periodo", "fator_1", "fator_2"
    ]

    # Atualizar apenas os ficheiros do N executado nesta chamada.
    for experiment in experiments:
        numero = experiment["N"]
        resumo_numero = summary_df_novo[summary_df_novo["numero"] == numero]
        medicoes_numero = measurements_df_novo[measurements_df_novo["numero"] == numero]

        caminho_resumo_numero = f"results/shor_{numero}_summary.csv"
        caminho_medicoes_numero = f"results/shor_{numero}_measurements.csv"

        resumo_numero.to_csv(
            caminho_resumo_numero,
            index=False,
            encoding="utf-8"
        )
        medicoes_numero.to_csv(
            caminho_medicoes_numero,
            index=False,
            encoding="utf-8"
        )

        periodo = resumo_numero.iloc[0]["periodo"]
        periodo = int(periodo) if pd.notna(periodo) else None
        caminho_grafico = f"plots/shor_{numero}_measurement_distribution.png"
        criar_grafico_distribuicao_fases(
            medicoes_numero,
            numero,
            periodo,
            caminho_grafico
        )
        print(f"  {caminho_grafico}")

    # Ler primeiro os CSV gerais antigos, caso existam, para recuperar execuções
    # feitas por versões anteriores que ainda não criavam ficheiros individuais.
    resumos_consolidados = []
    medicoes_consolidadas = []

    caminho_resumo_geral = "results/shor_summary.csv"
    caminho_medicoes_geral = "results/shor_measurements.csv"

    if os.path.exists(caminho_resumo_geral):
        resumo_geral_antigo = pd.read_csv(caminho_resumo_geral)
        if "numero" in resumo_geral_antigo.columns:
            resumos_consolidados.append(
                resumo_geral_antigo.reindex(columns=colunas_resumo)
            )

    if os.path.exists(caminho_medicoes_geral):
        medicoes_gerais_antigas = pd.read_csv(caminho_medicoes_geral)
        if {"numero", "valor_decimal"}.issubset(medicoes_gerais_antigas.columns):
            medicoes_consolidadas.append(
                medicoes_gerais_antigas.reindex(columns=colunas_medicoes)
            )

    # Os ficheiros individuais têm prioridade sobre os CSV gerais antigos.
    for experimento_disponivel in EXPERIMENTS_DISPONIVEIS:
        numero = experimento_disponivel["N"]
        caminho_resumo_numero = f"results/shor_{numero}_summary.csv"
        caminho_medicoes_numero = f"results/shor_{numero}_measurements.csv"

        if os.path.exists(caminho_resumo_numero):
            resumo_guardado = pd.read_csv(caminho_resumo_numero)
            if not resumo_guardado.empty and "numero" in resumo_guardado.columns:
                resumos_consolidados.append(
                    resumo_guardado.reindex(columns=colunas_resumo)
                )

        if os.path.exists(caminho_medicoes_numero):
            medicoes_guardadas = pd.read_csv(caminho_medicoes_numero)
            if (
                not medicoes_guardadas.empty
                and {"numero", "valor_decimal"}.issubset(medicoes_guardadas.columns)
            ):
                medicoes_consolidadas.append(
                    medicoes_guardadas.reindex(columns=colunas_medicoes)
                )

    if resumos_consolidados:
        summary_df = pd.concat(resumos_consolidados, ignore_index=True)
        summary_df = summary_df.drop_duplicates(subset=["numero"], keep="last")
        summary_df = summary_df.sort_values("numero").reset_index(drop=True)
    else:
        summary_df = summary_df_novo.reindex(columns=colunas_resumo)

    if medicoes_consolidadas:
        measurements_df = pd.concat(medicoes_consolidadas, ignore_index=True)
        measurements_df = measurements_df.drop_duplicates(
            subset=["numero", "valor_decimal"],
            keep="last"
        )
        measurements_df = measurements_df.sort_values(
            ["numero", "valor_decimal"]
        ).reset_index(drop=True)
    else:
        measurements_df = measurements_df_novo.reindex(columns=colunas_medicoes)

    summary_df.to_csv(
        caminho_resumo_geral,
        index=False,
        encoding="utf-8"
    )
    measurements_df.to_csv(
        caminho_medicoes_geral,
        index=False,
        encoding="utf-8"
    )

    # Atualizar a comparação sempre que existirem resultados dos dois módulos.
    caminho_comparacao = "plots/shor_resources_comparison.png"
    numeros_guardados = (
        set(summary_df["numero"].dropna().astype(int).tolist())
        if not summary_df.empty else set()
    )
    numeros_esperados = {item["N"] for item in EXPERIMENTS_DISPONIVEIS}

    if numeros_esperados.issubset(numeros_guardados):
        figura = criar_grafico_comparacao_recursos(
            summary_df[summary_df["numero"].isin(numeros_esperados)]
        )
        figura.savefig(caminho_comparacao, dpi=160, bbox_inches="tight")
        plt.close(figura)
        print(f"  {caminho_comparacao}")
    elif os.path.exists(caminho_comparacao):
        os.remove(caminho_comparacao)

    print("\nResultados guardados:")
    print("  results/shor_summary.csv (todos os N já executados)")
    print("  results/shor_measurements.csv (todos os N já executados)")
    for experiment in experiments:
        numero = experiment["N"]
        print(f"  results/shor_{numero}_summary.csv")
        print(f"  results/shor_{numero}_measurements.csv")
        print(f"  plots/shor_{numero}_measurement_distribution.png")
    if numeros_esperados.issubset(numeros_guardados):
        print(f"  {caminho_comparacao}")


if __name__ == "__main__":
    main()
