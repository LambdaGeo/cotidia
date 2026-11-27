"""Hash de senha, JWT e tokens pessoais."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_hasher = PasswordHasher()
_ALGORITMO = "HS256"
# Prefixo público, não é segredo: ajuda a reconhecer tokens vazados em logs.
PREFIXO_TOKEN_PESSOAL = "at_"  # nosec B105


def hash_senha(senha: str) -> str:
    return _hasher.hash(senha)


def senha_confere(senha: str, senha_hash: str) -> bool:
    try:
        return _hasher.verify(senha_hash, senha)
    except VerifyMismatchError:
        return False


def criar_jwt(usuario_id: int, chave: str, minutos: int) -> str:
    agora = datetime.now(UTC)
    dados = {"sub": str(usuario_id), "iat": agora, "exp": agora + timedelta(minutes=minutos)}
    return jwt.encode(dados, chave, algorithm=_ALGORITMO)


def usuario_id_do_jwt(token: str, chave: str) -> int | None:
    try:
        dados = jwt.decode(token, chave, algorithms=[_ALGORITMO])
        return int(dados["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


def novo_token_pessoal() -> str:
    return PREFIXO_TOKEN_PESSOAL + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
