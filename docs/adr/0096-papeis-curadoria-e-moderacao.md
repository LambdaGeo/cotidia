# 0096. Papéis com grupos do Django: curadoria e moderação; item escondido é 404

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0004 (autorização nos serviços), 0005 (404 para recursos de outros),
  0007 (privado por padrão), 0021 (autores e veículos), 0086 (posse dos dados do item),
  0090 (minhas publicações)

## Contexto e problema

Até aqui o Cotidia tinha só dois níveis: a conta comum e o superusuário. Pensando num
servidor para uma turma, ou aberto a mais gente, aparecem tarefas que não são de nenhum
dos dois: corrigir o catálogo comum (título errado, autor duplicado) e, no futuro, revisar
conteúdo público denunciado. Dar superusuário a quem faz isso entrega tudo, inclusive as
notas privadas, que o `/admin` mostrava.

Ao revisar os acessos, apareceu também uma falha: a página `/item/<id>/` (e "Quero
estudar", "Sou autor", a capa e a correção do item) abria qualquer item, até sem login.
Um item que só existe em registros privados de outra pessoa revelava título e autores, e
os números são sequenciais. As páginas de autor e de veículo já usavam o filtro certo
(`catalogo.itens_visiveis`, [0021](0021-autores-e-veiculos.md)); a do item, não. A função
`servicos.buscar_itens`, sem esse filtro, não era usada por nenhuma tela.

## Opções consideradas

1. **Campo de papel no Perfil** (`papel = usuario | curador | ...`). Um papel por pessoa e
   permissões escritas à mão. Descartada.
2. **Grupos e permissões do Django (escolhida).** O admin já sabe lidar com eles, uma
   pessoa pode ter mais de um papel e as checagens viram `has_perm`.
3. **Esperar a fila de denúncias para criar os papéis.** Adia a separação que é barata
   agora. Descartada.

## Decisão

- **Papéis** (`tracker/papeis.py`):
  - *Usuário:* qualquer conta, como antes.
  - *Curadoria:* ver, alterar e mesclar itens, autorias, autores e veículos (apaga autor e
    veículo porque a mesclagem apaga os repetidos). Nenhuma permissão sobre registros,
    sessões, coleções ou perfis.
  - *Moderação:* só a permissão `tracker.moderar_conteudo` (no Perfil). Reserva o papel; a
    fila de denúncias, a ocultação e o aviso ao autor ficam para quando o app abrir.
  - *Administrador:* o superusuário.
- **Os grupos nascem com o banco.** Um receptor de `post_migrate` cria os dois grupos e
  acerta as permissões depois de cada `migrate`, sem mexer em quem está neles. Para dar um
  papel, o administrador põe a conta no grupo pelo `/admin`; quem vai mesclar no admin
  também precisa de "Membro da equipe".
- **Curadoria no app.** `pode_editar_item` aceita quem tem `tracker.change_item`. O
  curador vê "Atualizar dados" em qualquer item e abre também os itens escondidos.
- **Item escondido é 404** ([0005](0005-404-para-recursos-de-outros.md)).
  `servicos.item_visivel` decide: público, publicação de alguém, na lista do leitor,
  cadastrado por ele, ou leitor da curadoria. Vale para a página do item, "Quero
  estudar", "Sou autor", a capa oficial e a correção. `buscar_itens` saiu.
- **O admin não mostra notas.** O registro perde o campo `notas` no formulário e na busca;
  a sessão perde a `nota`. Nem o superusuário lê as notas pelo admin.
- **`copiar_do_sqlite`** aceita um destino que só tem os grupos dos papéis, que o
  `migrate` cria; o `loaddata` os reaproveita pelo nome.

## Consequências

- Boas: os papéis existem no código sem tela nova; a curadoria corrige o catálogo sem ver
  dado pessoal; fecha a leitura de itens privados pelo número.
- Ruins: quem tinha o link de um item que outra pessoa só tem em privado passa a ver 404.
  O superusuário ainda pode ler as notas direto no banco; o admin só deixa de oferecer.
- Próximos passos, se o app abrir ao público: modelo de denúncia, campo "oculto" em
  registro, coleção e bio, a página da moderação e o registro de cada decisão. O papel de
  professor depende de existir turma.
