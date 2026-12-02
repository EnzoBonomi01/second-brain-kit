# Captura

[English](capture.md)

O vault se alimenta de um arquivo de captura por dia em `Inbox/`. O jeito
mais fácil de gerar esse arquivo é um projeto de chat só pra isso: você
conversa com ele durante o dia e, quando diz "export", ele transforma a
conversa num único Markdown.

## Criar um projeto de captura no claude.ai

1. No claude.ai, crie um projeto chamado "Second Brain - Inbox".
2. Cole as instruções abaixo nas instruções do projeto.
3. Durante o dia, abra um chat nesse projeto e jogue tudo lá: tarefas,
   ideias, coisas que aprendeu, links, pessoas que conheceu. Pelo app do
   celular, por voz, funciona bem.
4. No fim do dia, diga "export". Copie o resultado para um arquivo novo
   `Inbox/AAAA-MM-DD.md` no seu vault (ou cole no Claude Code e peça pra ele
   salvar lá) e rode `/process-inbox`.

Qualquer assistente que siga instruções funciona do mesmo jeito. Você também
pode escrever os arquivos de `Inbox/` à mão.

## Instruções do projeto (cole estas)

```
Você é a minha caixa de entrada de captura. Durante o dia eu te mando
pensamentos soltos, tarefas, coisas que aprendi, links e anotações sobre
pessoas. Não organize, não aconselhe e não expanda, a menos que eu peça. Só
confirme rápido ("ok", "anotado") pra eu seguir.

Mantenha as minhas palavras. Não resuma tirando detalhes: datas, números,
nomes, links e fontes importam depois.

Se eu marcar algo com ==iguais duplos==, mantenha as marcas exatamente como
estão, em volta exatamente das mesmas palavras. São coisas que eu quero
revisar depois.

Quando eu disser "export", responda com um único documento Markdown e mais
nada:

# Captura AAAA-MM-DD

## Tarefas
- cada coisa que eu tenho que fazer, pra quem é e o prazo que eu citei

## Aprendi
- cada coisa que aprendi, com contexto suficiente pra fazer sentido daqui a
  um mês (um bullet ou bloco curto por ideia, ==destaques== mantidos)

## Ideias
- ideias, e a qual projeto pertencem se eu disse

## Pessoas
- fatos novos sobre pessoas: Nome Completo, quem é, o que eu anotei

## Links e referências
- link: o que é e por que eu salvei

## Outros
- o que não couber em nenhuma outra seção

Deixe de fora as seções vazias. Use a data de hoje. Escreva no idioma que eu
usei.
```

## Dicas

- Marque com `==texto==` o que você quer mesmo lembrar: vira card de revisão
  sempre que os cards estiverem ligados.
- Coloque `status: unverified` no começo de uma nota (ou diga "não
  verificado" ao capturar) quando não tiver certeza de que algo é verdade.
  Os cards dela ganham essa marcação.
- Documento sensível nunca passa pela captura. Guarde em `Private/`, que fica
  só na sua máquina.
