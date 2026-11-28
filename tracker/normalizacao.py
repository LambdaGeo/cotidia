"""Chaves normalizadas para reconhecer o mesmo autor ou veículo escrito de outro jeito.

"YouTube", "Youtube" e "youtube" têm a mesma chave; "Gilberto Câmara" e
"Camara, Gilberto" também. Funções puras, sem acesso ao banco (usadas também
pela migração que converte os autores antigos).
"""

import re
import unicodedata


def chave_texto(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def separar_nome(completo: str) -> tuple[str, str]:
    """Devolve (nome, sobrenome). 'Sobrenome, Nome' é respeitado; sem vírgula,
    a última palavra é o sobrenome."""
    completo = re.sub(r"\s+", " ", completo).strip()
    if "," in completo:
        sobrenome, nome = (p.strip() for p in completo.split(",", 1))
        return nome, sobrenome
    partes = completo.split(" ")
    if len(partes) == 1:
        return "", partes[0]
    return " ".join(partes[:-1]), partes[-1]


def chave_autor(nome: str, sobrenome: str) -> str:
    return f"{chave_texto(sobrenome)}|{chave_texto(nome)}"
