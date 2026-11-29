import math
import os
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.ticker import MaxNLocator

from src.classical.rsa_demo import RSA_EXEMPLOS, demonstrar_recuperacao_rsa


ROOT_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Criptografia clássica e quântica",
    page_icon="⚛️",
    layout="wide"
)

if "grover_run" not in st.session_state:
    st.session_state.grover_run = None
if "shor_runs" not in st.session_state:
    st.session_state.shor_runs = {}


# Executa uma experiência e confirma que os ficheiros esperados foram criados.
def executar_experiencia(modulo, argumentos, mensagem, ficheiros):
    ambiente = os.environ.copy()
    ambiente["PYTHONUTF8"] = "1"

    try:
        with st.spinner(mensagem):
            resultado = subprocess.run(
                [sys.executable, "-m", modulo, *argumentos],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
                env=ambiente
            )

        if resultado.returncode != 0:
            st.error("A execução terminou com um erro.")
            detalhes = resultado.stderr or resultado.stdout
            if detalhes:
                with st.expander("Ver detalhes do erro"):
                    st.code(detalhes)
            return None

        ficheiros_gerados = {}
        for nome, caminho_relativo in ficheiros.items():
            caminho = ROOT_DIR / caminho_relativo
            if not caminho.exists():
                raise FileNotFoundError(f"Não foi criado o ficheiro {caminho_relativo}.")
            ficheiros_gerados[nome] = caminho

        st.success("Execução concluída.")
        return {"ficheiros": ficheiros_gerados}

    except subprocess.TimeoutExpired:
        st.error("A execução ultrapassou o limite de 300 segundos.")
    except Exception as erro:
        st.error(f"Não foi possível concluir a execução: {erro}")

    return None


# Lê os resultados CSV da execução atual.
def carregar_csv(execucao, nome):
    if execucao is None:
        return None

    caminho = execucao["ficheiros"].get(nome)
    if caminho is None or not caminho.exists():
        return None

    return pd.read_csv(caminho)


# Cria a comparação dos recursos de Shor com escalas independentes.
def criar_grafico_recursos_shor(linhas):
    etiquetas = [f"N = {linha['N']}" for linha in linhas]
    metricas = [
        ("Qubits", "Qubits"),
        ("Profundidade", "Profundidade"),
        ("Operações", "Operações")
    ]

    figura, eixos = plt.subplots(1, 3, figsize=(11, 3.8))

    for eixo, (coluna, titulo) in zip(eixos, metricas):
        valores = [int(linha[coluna]) for linha in linhas]
        barras = eixo.bar(etiquetas, valores)
        eixo.set_title(titulo)
        eixo.set_ylim(0, max(valores) * 1.2)
        eixo.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        eixo.grid(axis="y", alpha=0.25)
        eixo.set_axisbelow(True)

        for barra, valor in zip(barras, valores):
            eixo.annotate(
                f"{valor:,}".replace(",", " "),
                (barra.get_x() + barra.get_width() / 2, barra.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom"
            )

    figura.tight_layout()
    return figura


# Apresenta a experiência de Grover sobre S-AES.
def apresentar_grover():
    st.title("Grover | S-AES")
    st.write("Pesquisa quântica de uma chave a partir de um par de texto original e cifrado.")

    if st.button("Executar Grover", type="primary"):
        st.session_state.grover_run = None
        execucao = executar_experiencia(
            "experiments.run_grover",
            [],
            "A executar Grover...",
            {
                "resumo": "results/grover_reversivel_4_bits_summary.csv",
                "contagens": "results/grover_reversivel_4_bits_counts.csv",
                "grafico": "plots/grover_reversivel_4_bits.png"
            }
        )
        if execucao:
            st.session_state.grover_run = execucao

    execucao = st.session_state.grover_run
    if execucao is None:
        st.caption("Executa a experiência para consultar os resultados.")
        return

    resumo = carregar_csv(execucao, "resumo")
    contagens = carregar_csv(execucao, "contagens")
    if resumo is None or resumo.empty:
        st.error("Não foi possível ler os resultados de Grover.")
        return

    linha = resumo.iloc[0]
    st.divider()

    topo = st.columns(4)
    topo[0].metric("Probabilidade experimental", f"{linha['probabilidade_experimental']:.1%}")
    topo[1].metric("Probabilidade teórica", f"{linha['probabilidade_teorica']:.1%}")
    topo[2].metric("Iterações", int(linha["iteracoes"]))
    topo[3].metric("Qubits", int(linha["qubits_totais"]))

    baixo = st.columns(2)
    baixo[0].metric("Profundidade", f"{int(linha['profundidade']):,}".replace(",", " "))
    baixo[1].metric("Operações", f"{int(linha['operacoes']):,}".replace(",", " "))

    st.subheader("Amplificação da probabilidade")
    st.image(str(execucao["ficheiros"]["grafico"]), use_container_width=True)

    if contagens is not None:
        st.subheader("Resultados das medições")
        st.bar_chart(contagens.set_index("estado_binario")[["contagem"]])

    bits_variaveis = int(linha.get("bits_variaveis", 4))
    bits_totais = 16  # A chave S-AES tem 16 bits.
    theta_chave_completa = math.asin(math.sqrt(1 / (1 << bits_totais)))
    iteracoes_completa = round(math.pi / (4 * theta_chave_completa) - 0.5)

    st.caption(
        f"Pesquisa parcial: {bits_variaveis} dos {bits_totais} bits da chave. "
        f"A pesquisa teórica dos 16 bits exigiria cerca de {iteracoes_completa} "
        "iterações de Grover; não é executada nesta experiência."
    )

    with st.expander("Descarregar resultados"):
        resumo_path = execucao["ficheiros"]["resumo"]
        contagens_path = execucao["ficheiros"]["contagens"]
        col1, col2 = st.columns(2)
        col1.download_button("Resumo CSV", resumo_path.read_bytes(), resumo_path.name, "text/csv")
        col2.download_button("Medições CSV", contagens_path.read_bytes(), contagens_path.name, "text/csv")


# Apresenta a experiência de Shor e a demonstração RSA.
def apresentar_shor():
    st.title("Shor | RSA")
    st.write("Fatoriza um módulo RSA pequeno e demonstra a recuperação da chave privada.")

    numero = st.selectbox("Escolhe o módulo N", [15, 21], key="shor_numero")
    exemplo = RSA_EXEMPLOS[numero]
    st.caption(f"Chave pública didática: N = {numero}, e = {exemplo['e']}. Módulo pequeno, sem padding.")

    if st.button("Executar Shor", type="primary"):
        st.session_state.shor_runs.pop(numero, None)
        execucao = executar_experiencia(
            "experiments.run_shor",
            ["--number", str(numero)],
            f"A executar Shor para N = {numero}...",
            {
                "resumo": f"results/shor_{numero}_summary.csv",
                "medicoes": f"results/shor_{numero}_measurements.csv",
                "grafico_medicoes": f"plots/shor_{numero}_measurement_distribution.png"
            }
        )
        if execucao:
            st.session_state.shor_runs[numero] = execucao

    execucao = st.session_state.shor_runs.get(numero)
    if execucao is not None:
        resumo = carregar_csv(execucao, "resumo")

        if resumo is None or resumo.empty:
            st.error("Não foi possível ler os resultados de Shor.")
            return

        linha = resumo.iloc[0]
        periodo = int(linha["periodo"]) if pd.notna(linha["periodo"]) else None
        fator_1 = int(linha["fator_1"]) if pd.notna(linha["fator_1"]) else None
        fator_2 = int(linha["fator_2"]) if pd.notna(linha["fator_2"]) else None

        st.divider()
        topo = st.columns(4)
        topo[0].metric("Período", periodo if periodo is not None else "—")
        topo[1].metric(
            "Fatores",
            f"{fator_1} × {fator_2}" if fator_1 is not None and fator_2 is not None else "—"
        )
        topo[2].metric("Medições válidas", f"{int(linha['medicoes_validas'])}/{int(linha['medicoes'])}")
        topo[3].metric("Qubits", int(linha["qubits"]))

        baixo = st.columns(2)
        baixo[0].metric("Profundidade", f"{int(linha['profundidade']):,}".replace(",", " "))
        baixo[1].metric("Operações", f"{int(linha['operacoes']):,}".replace(",", " "))

        if fator_1 is not None and fator_2 is not None and fator_1 * fator_2 == numero:
            demonstracao = demonstrar_recuperacao_rsa(numero, fator_1, fator_2)
            if demonstracao:
                st.subheader("Chave privada recuperada")
                chave = st.columns(3)
                chave[0].metric("φ(N)", demonstracao["phi"])
                chave[1].metric("Expoente público e", demonstracao["e"])
                chave[2].metric("Expoente privado d", demonstracao["d"])
                st.success(
                    f"Mensagem: {demonstracao['mensagem']} → "
                    f"cifrada: {demonstracao['cifra']} → "
                    f"recuperada: {demonstracao['mensagem_recuperada']}"
                )
            else:
                st.warning("Não foi possível validar a recuperação da chave privada.")
        else:
            st.warning("Não foram encontrados fatores válidos nesta execução.")

        st.subheader("Distribuição das fases medidas")
        st.image(
            str(execucao["ficheiros"]["grafico_medicoes"]),
            use_container_width=True
        )

        with st.expander("Descarregar resultados"):
            resumo_path = execucao["ficheiros"]["resumo"]
            medicoes_path = execucao["ficheiros"]["medicoes"]
            col1, col2 = st.columns(2)
            col1.download_button("Resumo CSV", resumo_path.read_bytes(), resumo_path.name, "text/csv")
            col2.download_button("Medições CSV", medicoes_path.read_bytes(), medicoes_path.name, "text/csv")

    linhas = []
    for modulo in (15, 21):
        resumo_modulo = carregar_csv(st.session_state.shor_runs.get(modulo), "resumo")
        if resumo_modulo is not None and not resumo_modulo.empty:
            item = resumo_modulo.iloc[0]
            linhas.append({
                "N": modulo,
                "Qubits": int(item["qubits"]),
                "Profundidade": int(item["profundidade"]),
                "Operações": int(item["operacoes"])
            })

    if len(linhas) == 2:
        st.divider()
        st.subheader("Comparação dos recursos de Shor")
        st.dataframe(pd.DataFrame(linhas).set_index("N"), use_container_width=True)
        figura = criar_grafico_recursos_shor(linhas)
        st.pyplot(figura, use_container_width=True)
        plt.close(figura)


# Navegação principal.
st.sidebar.title("Criptografia clássica e quântica")
pagina = st.sidebar.radio("Secções", ["Visão geral", "Grover | S-AES", "Shor | RSA"])

if pagina == "Visão geral":
    st.title("Impacto da computação quântica na criptografia")
    st.write(
        "Este protótipo demonstra o funcionamento de dois algoritmos quânticos "
        "e o seu impacto na criptografia: Grover, aplicado à cifra S-AES, e Shor, "
        "aplicado à fatorização de módulos RSA de pequena dimensão."
    )
    esquerda, direita = st.columns(2)
    with esquerda:
        st.subheader("Grover")
        st.write(
            "O algoritmo de Grover aumenta a probabilidade de identificar a chave "
            "correta através da amplificação de amplitude."
        )
    with direita:
        st.subheader("Shor")
        st.write(
            "O algoritmo de Shor permite fatorizar os módulos RSA utilizados "
            "nesta demonstração. A partir dos fatores encontrados, é possível "
            "recuperar a chave privada."
        )
elif pagina == "Grover | S-AES":
    apresentar_grover()
else:
    apresentar_shor()
