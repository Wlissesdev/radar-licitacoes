# Radar Licitações — Security baseline

## Dados e integrações
O produto consulta dados públicos do PNCP, mantém SQLite local e pode usar provedores externos de LLM. Chaves de provedores e bot Telegram devem ficar em variáveis de ambiente, nunca em config.yaml, código ou logs.

## Controles no repositório
- Configuração LLM usa chave por nome de variável de ambiente.
- Cliente de URL aplica limites de timeout, redirecionamento, tamanho e bloqueio de hosts/IPs não públicos.
- Acesso SQLite usa parâmetros nas consultas de dados e lista de permissões para identificadores SQL dinâmicos.
- Arquivo de banco recebe permissões POSIX restritas quando suportadas pelo sistema operacional.
- Não enviar mensagens a terceiros automaticamente; saídas são rascunhos/revisão humana conforme o README.
- Origem pública dos editais e opt-out devem ser preservados.

## Verificações pendentes
- Executar unittest discover no ambiente CI.
- Confirmar que .env e diretórios data/logs/backups ficam fora do Git.
- Revisar dependências periodicamente e testar amostras de edital sem enviar dados pessoais desnecessários a provedores LLM.

Este baseline descreve controles do código, não uma auditoria formal.
