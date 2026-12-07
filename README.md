# O Impacto da Computação Quântica na Segurança dos Sistemas Criptográficos Clássicos: Análise dos Algoritmos de Shor e Grover sobre o RSA e o AES

Projeto de grupo da unidade curricular **Segurança em Redes e Sistemas de Informação (SRSI)**, ISCTE, 2026/2027.

Docentes: Prof. Valderi Reis Quietinho Leithardt e Prof. Maurício Machado da Rosa

| Nome | N.º |
|---|---|
| Francisco Lopes | 111358 |
| Francisco Peixoto | 111270 |
| Inês Batista | 142875 |
| Raul Azevedo | 111479 |

# Descrição do Projeto 

Estudo do impacto da computação quântica na segurança de sistemas criptográficos clássicos, com foco nos algoritmos de Shor e Grover e na sua relação com o RSA e o AES.

O projeto inclui implementações e experiências em simuladores quânticos, bem como um protótipo com interface gráfica para executar e visualizar os algoritmos.

## Implementações

- S-AES clássico 
- Algoritmo de Grover aplicado à pesquisa de chaves do S-AES
- Algoritmo de Shor aplicado à fatorização de módulos RSA de pequena dimensão (N = 15 e N = 21)
- Demonstração da recuperação da chave privada RSA a partir dos fatores encontrados por Shor
- Interface gráfica para executar as experiências e consultar os resultados

## Tecnologias 

- Python
- Qiskit
- Qiskit Aer
- NumPy
- Pandas
- Matplotlib
- Streamlit
- cryptography

## Estrutura

- `app.py`: aplicação gráfica desenvolvida com Streamlit
- `src/`: implementações dos algoritmos
- `experiments/`: scripts de execução experimental
- `results/`: resultados experimentais
- `plots/`: gráficos gerados
- `report/`: relatório em PDF da componente teórica e prática do projeto
- `requirements.txt`: dependências do projeto

## Instalação

1. **Criar o ambiente virtual:**
   ```bash
   python -m venv .venv
   ```
2. **Ativar o ambiente virtual:**
   - **Windows (Git Bash):**
    ```bash
    source .venv/Scripts/activate
    ```
   - **Windows (PowerShell):**
    ```powershell
    .\.venv\Scripts\Activate.ps1
    ```
   - **Windows (Command Prompt / CMD):**
    ```cmd
    .venv\Scripts\activate.bat
    ```
   - **Linux / macOS:**
    ```bash
    source .venv/bin/activate
    ```
3. **Instalar as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

## Execução

Para iniciar a aplicação gráfica, na pasta principal do projeto executar:

```bash
streamlit run app.py
```

As experiências também podem ser executadas individualmente através dos respetivos scripts:

```bash
python -m experiments.run_grover
python -m experiments.run_shor --number 15
python -m experiments.run_shor --number 21
```
