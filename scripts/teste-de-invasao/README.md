# Teste de invasão da configuração de turma

Scripts para atacar uma cópia local do Cotidia com a configuração de turma (`AT_TERMO=1`,
`AT_VITRINE=0`, `AT_CADASTRO=0`) e dados inventados: uma conta de administrador e dois alunos,
Ana e Bob. Os achados e as correções estão na [ADR 0123](../../docs/adr/0123-achados-do-teste-de-invasao.md).

Rode numa cópia local, nunca num servidor com dados de verdade:

```sh
source scripts/teste-de-invasao/env.sh
python manage.py migrate
python manage.py shell < scripts/teste-de-invasao/semear.py
python -m uvicorn config.asgi:application --host 127.0.0.1 --port 8765 &
python scripts/teste-de-invasao/acesso.py
python scripts/teste-de-invasao/xss.py
python scripts/teste-de-invasao/reteste.py
python scripts/teste-de-invasao/csrf_e_login.py   # por último: pausa o login do Bob
```

Para conferir HSTS e cookies Secure, suba outra cópia com `AT_HTTPS=1` e mande
`X-Forwarded-Proto: https` do próprio computador. Os testes automatizados que guardam as
correções estão listados na ADR 0123.
