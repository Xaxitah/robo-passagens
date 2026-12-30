# Robô de passagens

Vigia passagens de Campo Grande para a Alemanha (Frankfurt, Hannover, Hamburgo e Berlim), ida e volta, para 2 pessoas.
Avisa no Telegram e mostra tudo num painel: <https://xaxitah.github.io/robo-passagens/>.

## O que ele faz

| Hora de Campo Grande | O que acontece |
|---|---|
| 0h, 2h, 12h, 18h | 1 busca: vai 14/07, volta 28/07 |
| 5h | 4 buscas: vai 14/07 e volta 27, 28 ou 29/07; vai 13/07 e volta 28/07 |
| 6h | resumo do dia no Telegram |

- Avisa na hora só quando o preço é até R$ 17.000 **e** é o menor já visto.
- Mande `/parar` no Telegram para ele parar e `/ligar` para voltar. Ele lê o recado na próxima execução, então pode demorar algumas horas.
- O GitHub pode atrasar uma execução. Cada horário tem uma segunda chance 30 minutos depois, e nenhuma busca se repete.

## Onde mexer

- Datas, limite, horários e aeroportos: `robo/config.py`. O painel repete o limite, os aeroportos e os horários no começo de `painel/painel.js`; os horários também estão em `.github/workflows/robo.yml`.
- Segredos, em *Settings → Secrets and variables → Actions*: `SERPAPI_KEY`, `TELEGRAM_TOKEN` e `TELEGRAM_CONVERSA`. Nunca no código.
- Testes: `python -m unittest`.
- Painel com dados de exemplo: `python -m testes.gerar_exemplos <pasta>`.
- Rodar agora: aba *Actions* → *Robô de passagens* → *Run workflow*.

Os preços vêm do Google Voos pela [SerpApi](https://serpapi.com) (plano grátis, 250 buscas por mês; o robô usa até 248).
O leitor foi adaptado do FareBot; ver `LICENCAS.md`.
