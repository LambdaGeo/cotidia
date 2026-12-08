# Critérios e princípios de UX do Cotidia

Este documento junta **como** avaliamos a usabilidade e **quais princípios** o app segue.
As decisões em si ficam nas ADRs (`docs/adr`); o histórico das rodadas de avaliação, em
[`analise-2026-12.md`](analise-2026-12.md); a linguagem visual (cores, tipografia, fundamentos), em
[`linguagem-visual.md`](linguagem-visual.md). Antes de mudar uma tela, leia as seções 2 e 3.

## 1. Como avaliamos

### 1.1 Critérios

**Heurísticas de Nielsen** (as 10, com gravidade de 1 a 4):

| | Heurística | Pergunta que fazemos |
|---|---|---|
| H1 | Visibilidade do estado | O app mostra o que está acontecendo? (cronômetro, "Guardado ✓") |
| H2 | Linguagem de quem usa | Os termos são os de quem estuda, não os de quem programou? |
| H3 | Controle e liberdade | Dá para desfazer ou sair sem custo? |
| H4 | Consistência e padrões | A mesma coisa aparece sempre do mesmo jeito? |
| H5 | Prevenção de erros | Ações destrutivas pedem confirmação? |
| H6 | Reconhecer em vez de lembrar | A opção está à vista quando é preciso? |
| H7 | Flexibilidade | Há atalhos para quem usa muito (marcas digitadas, seleção em lote)? |
| H8 | Estética e minimalismo | Só o que importa na tela? |
| H9 | Recuperação de erros | A mensagem diz o que fazer? |
| H10 | Ajuda | O caminho se explica sozinho (estados vazios, dicas)? |

Gravidade: **4** impede o uso · **3** problema sério · **2** atrapalha · **1** cosmético.

**Leis de UX**

- **Fitts**: alvos pequenos e longe são difíceis; ações principais grandes e perto do polegar.
- **Hick**: muitas opções juntas atrasam a escolha; mostrar pouco por vez.
- **Jakob**: as pessoas esperam que funcione como os apps que já usam (Duolingo, Kindle).

**Acessibilidade (WCAG 2.2) e guias de celular**

- Contraste: texto ≥ 4,5:1; ícones e bordas de controles ≥ 3:1 (1.4.3 e 1.4.11).
- Alvo de toque: mínimo 24 px (2.5.8); recomendado 44 px (Apple) / 48 dp (Android).
- Nada só pela cor: estado sempre com texto, ícone ou forma junto.
- Todo controle com nome acessível (`aria-label` quando só tem ícone).

**Análise de tarefas**: contamos os toques das tarefas do dia a dia. Se a tarefa diária é
longa, o hábito não pega.

| Tarefa | Meta de toques |
|---|---|
| Começar um hábito do dia | 1 |
| Anotar durante a sessão | 2 |
| Parar e salvar | 2 |
| Revisar cartões | 1 a partir do Início |
| Ver os amigos | 1 |

### 1.2 Método de uma rodada

1. Conta de demonstração no Docker (dados realistas, nunca a conta pessoal).
2. Capturas no celular (390 × 844) e no computador (1280 × 800), modo claro e escuro quando
   a mudança mexe em cor.
3. Medição por script dos alvos de toque (elementos com menos de 32 px de altura ou largura).
4. Achados com heurística e gravidade; proposta numerada; quem decide escolhe os itens.
5. Cada rodada vira uma seção em `analise-2026-12.md`; mudanças de comportamento viram ADR.

## 2. Princípios do app

### Estrutura

- **Celular primeiro.** Cinco abas embaixo no máximo: Início · Biblioteca · Caderno ·
  Progresso · Amigos (ADR 0041, 0061, 0071).
- **Início é o dia**: hábitos de hoje, cartões para revisar, o que continuar (ADR 0041).
- **Um + por aba**, que cria o que a aba mostra (ADR 0064).
- **Opções escondidas num lugar só: o ⋯.** O "▸" fica só para o que pertence ao próprio
  bloco (ex.: "alterar progresso" junto da barra) (ADR 0072).
- **Seleção de vários** pelo mesmo padrão em todo lugar: ☑ ou toque longo, barra embaixo
  (ADR 0045, 0055, 0060).

### Visual

- **Um botão primário por tela.** O resto é secundário (contorno) ou link. `.botao.secundario`
  vale para links e resumos, não só para `<button>`.
- **Ícones de traço fino** (`_icone.html`, `_icone_nota.html`), no estilo da navegação.
  **Sem emojis na interface**, exceto o 🔥 da ofensiva, que virou marca.
- **Cor pelo estado** da barra do cronômetro: ciano rodando, cinza pausado, amarelo
  esquecido, salmão em foco (ADR 0063).
- **Tema**: automático, claro ou escuro, escolhido por aparelho (ADR 0073).
- **Capas**: gerada por padrão; enviada só aparece para a própria pessoa (ADR 0044, 0070).

### Linguagem

- **Português simples, sem jargão técnico** ("Markdown" não aparece para quem usa).
- **Status neutros**, que servem para estudar e para produzir: Quero fazer · Em andamento ·
  Em espera · Concluído (ADR 0054).
- **Vocabulário fixo**: meta **Geral** (filtros dizem "Tudo"); **ofensiva** em semanas;
  **Destaque**, **Resumo**, **Ideia**, **Dúvida** nas anotações (ADR 0064, 0067, 0068).
- **Marcas em palavras** no texto das anotações (`Resumo:`, `Ideia:`, `Dúvida:`, `>`), que se
  leem fora do app (ADR 0069).
- **Positivo, sem culpa**: mostrar o que foi feito, não o que faltou ("2 de 3 cumpridos esta
  semana", sem "não dá mais") (adendo à ADR 0047).
- **Números honestos**: estimativas só com dados medidos (ritmo entre sessões, ADR 0053);
  sem estimativa para práticas.

### Anotações e cartões

- Anotar é texto livre com atalhos; nada obriga a usar as marcas (ADR 0030, 0067).
- **Qualquer anotação vira cartão**, no mesmo canto, em todo lugar; seleção de um trecho
  também (ADR 0067).
- Referência de página só quando faz sentido (página ou capítulo), numa linha própria
  (ADR 0065).

### Social

- **Para motivar, não para expor**: mostrar constância (ofensiva, dias, horas), não conteúdo
  (ADR 0070, 0071).
- **Nenhuma imagem enviada por pessoas** no social; avatares desenhados pelo app.
- **Privacidade por padrão**: itens privados; constância ocultável; anotações e cartões nunca
  públicos; sem login, a lista de pessoas mostra só quem tem algo público.
- **Pouca interação**: seguir, seguir de volta e (planejado) um aplauso de um toque; sem
  comentários nem ranking por minutos.

## 3. Checklist antes de publicar uma tela

- [ ] Uma ação principal clara; o resto secundário ou no ⋯.
- [ ] Alvos de toque ≥ 24 px (idealmente 44); links de texto com área ampliada.
- [ ] Contraste conferido no claro e no escuro.
- [ ] Sem emoji novo na interface; ícone de traço se precisar.
- [ ] Textos no vocabulário da seção 2; sem jargão.
- [ ] Estado vazio que diz o que fazer.
- [ ] Funciona sem JavaScript no essencial (`so-com-js` só para o que é melhoria).
- [ ] Captura no celular de 390 px antes do commit.
