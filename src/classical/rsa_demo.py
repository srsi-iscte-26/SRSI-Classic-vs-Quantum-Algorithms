# Funções para demonstrar, em pequena escala, o impacto da fatorização no RSA.

import math

from cryptography.hazmat.primitives.asymmetric import rsa


# Parâmetros públicos e mensagem usada em cada exemplo didático.
RSA_EXEMPLOS = {
    15: {"a": 7, "e": 3, "mensagem": 2},
    21: {"a": 2, "e": 5, "mensagem": 2}
}


# Verifica se um número é primo.
def eh_primo(numero):
    if numero < 2:
        return False

    for divisor in range(2, math.isqrt(numero) + 1):
        if numero % divisor == 0:
            return False

    return True


# Recupera a chave privada RSA a partir dos fatores encontrados por Shor.
def demonstrar_recuperacao_rsa(numero, fator_1, fator_2):
    if numero not in RSA_EXEMPLOS:
        raise ValueError(f"O módulo {numero} não está configurado para esta demonstração.")

    p, q = sorted((int(fator_1), int(fator_2)))

    if p == q or p * q != numero or not eh_primo(p) or not eh_primo(q):
        return None

    exemplo = RSA_EXEMPLOS[numero]
    e = exemplo["e"]
    mensagem = exemplo["mensagem"]

    phi = (p - 1) * (q - 1)
    lambda_n = math.lcm(p - 1, q - 1)

    if not (1 < e < numero) or math.gcd(e, lambda_n) != 1:
        return None

    # A biblioteca cryptography calcula o expoente privado a partir de e, p e q.
    # Esta função usa a função de Carmichael, λ(N), para obter o menor d válido.
    d = rsa.rsa_recover_private_exponent(e, p, q)

    if (e * d) % lambda_n != 1:
        return None

    if not (0 <= mensagem < numero):
        return None

    # RSA elementar sem padding, usado apenas para ilustrar o mecanismo matemático.
    texto_cifrado = pow(mensagem, e, numero)
    mensagem_recuperada = pow(texto_cifrado, d, numero)

    if mensagem_recuperada != mensagem:
        return None

    return {
        "p": p,
        "q": q,
        "phi": phi,
        "lambda": lambda_n,
        "e": e,
        "d": d,
        "mensagem": mensagem,
        "cifra": texto_cifrado,
        "mensagem_recuperada": mensagem_recuperada
    }
