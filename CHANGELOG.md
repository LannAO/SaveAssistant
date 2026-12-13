# Changelog

Each version's section becomes the notes of its release and is shown in the
app's update notice. Write it for the person using the app, in Portuguese.
A release is cut by raising `__version__` in `backend/save_assistant/__init__.py`
and adding its section here; when that reaches `main`, the workflow publishes
`v<version>`. Merges that keep the version publish nothing.

## [0.2.0]
- **Atualização automática:** o app avisa quando houver versão nova, mostra o que mudou e se atualiza com um clique, sem precisar baixar nada pelo site. Seus saves são mantidos.
- **Plantel reconhecido:** o export "Plantel – Equipa principal" do FM27 (todas as colunas) é importado sozinho, com atributos, estatísticas, contratos e valores.
- **Mapeamentos já incluídos:** os formatos de plantel e de recrutamento vêm instalados; não é preciso configurar nada.
- **Visual novo:** interface escura, com barra lateral, tipografia própria e painel com números em destaque.

## [0.1.0]
- Primeira versão para computador: janela própria, dados guardados na pasta do usuário, importação de CSV real do FM27 e páginas de elenco, desempenho, contratações, tática, plano, prioridades e decisões.
