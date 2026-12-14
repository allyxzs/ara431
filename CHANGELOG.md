# Changelog

## 1.0.0 — 2026-12-14

- Primeira prensagem do ARA 431 Vinil: gerador local de notas de lançamento.
- Leitura somente leitura de repositório Git local (`git log`, `--desde`,
  `--ate`, `--limite`, `--incluir-merges`) ou de arquivo de commits
  (`hash|autor|AAAA-MM-DD|assunto`, só assunto ou `git log --oneline`).
- Agrupamento por Conventional Commits com seção de mudanças incompatíveis
  (`!` e `BREAKING CHANGE:`), créditos e estatísticas da versão.
- Markdown pronto para colar, saída `--json` e `--saida arquivo.md`.
- Interface web em forma de disco de vinil (capa quadrada, disco girando,
  Lado A/B, encarte) em 127.0.0.1:4310, com API JSON 200/400/404/405.
- Exemplo embutido determinístico (versão 2.4.0, 12 commits sintéticos),
  gráfico SVG gerado pelo código e conferido byte a byte nos testes.
