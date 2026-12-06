# Website Checkup

**Um agente de checagem de websites para o Claude Code.** Você passa uma URL e ele audita o site antes ou depois do lançamento com um checklist de 97 itens, roda um crawler e navegadores reais, revisa o conteúdo e entrega um relatório único, priorizado, com as correções, as referências e os passos que só você pode fazer (Search Console, Bing, Cloudflare).

[English](README.md)

## O que ele checa

| # | Seção | Itens | Automático |
|---|---|---|---|
| 1 | Conteúdo e texto: placeholders, ortografia, checagem de fatos, autoria, páginas legais, rastros de ferramentas de IA | 10 | em parte |
| 2 | Essenciais: favicon, ícones de dispositivo, página 404, estilo de impressão | 4 | sim |
| 3 | Código: validação HTML/CSS, erros de JS, links quebrados, links rastreáveis, rotas com `#`, sem JavaScript | 8 | sim |
| 4 | Rastreamento e indexação: SSR, robots.txt, sitemap, `noindex`, canônicas, redirecionamentos, soft 404, páginas órfãs, hreflang | 9 | sim |
| 5 | SEO on-page e dados estruturados: títulos, descrições, H1, alt, Organization/LocalBusiness com `sameAs` | 6 | sim |
| 6 | GEO (busca por IA): política de robôs de IA, `llms.txt`, conteúdo pronto para resposta, consistência da marca, Bing, elegibilidade para a IA do Google | 6 | em parte |
| 7 | Compartilhamento: Open Graph, cards do X, imagens de compartilhamento, links sociais | 4 | em parte |
| 8 | Acessibilidade (WCAG 2.2 AA): axe, landmarks, foco no teclado, contraste, formulários, alvos de toque | 7 | em parte |
| 9 | Desempenho: LCP, INP, CLS, imagens, fontes, minificação, compressão, cache, PageSpeed | 9 | sim |
| 10 | Analytics e consentimento: tags instaladas, pixels só após a primeira interação, banner de cookies | 5 | em parte |
| 11 | Formulários e funcionalidades | 7 | em parte |
| 12 | Responsivo e navegadores: 320–2560 px, Chromium, Firefox, WebKit, perfis de celular e tablet | 3 | sim |
| 13 | Segurança: HTTPS, HSTS, cabeçalhos, `.git`/`.env` expostos, proteção do CMS | 6 | sim |
| 14 | Dia do lançamento | 7 | sim |
| 15 | Pós-lançamento: Search Console, sitemap, Inspeção de URL, Bing, Cloudflare Web Analytics | 6 | passo a passo |

A lista completa, com prioridade, critério de aprovação e referências oficiais de cada item, está em [CHECKLIST.md](skills/website-checkup/CHECKLIST.md). A seção 16 explica o que foi unido, atualizado e acrescentado em relação aos checklists clássicos (sai IE9, CSS Lint e "Google Webmaster Tools").

## O que ele não checa

O Website Checkup audita a **parte pública de um site**: tudo o que um visitante, um buscador ou um robô de IA alcança sem fazer login. Isso cobre por completo sites simples, blogs, portfólios e landing pages, e também as páginas públicas de sites em WordPress, lojas e aplicações web. Ele **não** testa o que roda por trás:

- **Banco de dados e código do servidor:** integridade dos dados, consultas, regras de negócio, APIs, tarefas em segundo plano.
- **Áreas com login:** contas, painéis, áreas de membros e painéis de administração. Ele só confere que não estão públicas nem indexadas.
- **Pagamentos e checkout:** carrinho, gateways de pagamento, fluxos de pedido e reembolso.
- **Teste de invasão:** SQL injection, XSS, falhas de autenticação, limite de requisições. Ele lê só sinais públicos (HTTPS, cabeçalhos, arquivos expostos). Para isso, use um scanner próprio como o [OWASP ZAP](https://www.zaproxy.org/), com autorização, ou contrate uma auditoria de segurança.
- **Carga e estresse:** como o site se comporta com muito tráfego. Use uma ferramenta como o [k6](https://grafana.com/oss/k6/).
- **Operação do servidor:** backups, restauração, proteção do servidor e monitoramento. Ele lista esses pontos como perguntas para o dono.
- **Sites muito grandes por inteiro:** o crawler checa 60 páginas por padrão. Aumente `--max-pages` ou trate o relatório como amostra.

A auditoria completa roda os scripts em Python, então precisa do Claude Code (ou de outro agente que execute comandos) numa máquina com Python. Onde os scripts não rodam, o agente ainda percorre o checklist lendo as páginas, com menos cobertura.

## Instalação

### Como plugin do Claude Code (recomendado)

```
/plugin marketplace add jvlioczar/website-checkup
/plugin install website-checkup@website-checkup
```

Depois é só pedir:

```
Checa https://example.com — vai ao ar semana que vem.
```

ou chamar a skill direto: `/website-checkup:website-checkup https://example.com`.

### Pelo skills CLI (Claude Code e outros agentes)

Instala só a skill `website-checkup`, listada no [skills.sh](https://www.skills.sh). Precisa do Node.js.

```bash
npx skills add jvlioczar/website-checkup -a claude-code
```

### Clonando o repositório

```bash
git clone https://github.com/jvlioczar/website-checkup
cd website-checkup
claude
```

O `CLAUDE.md` faz o Claude seguir a skill quando você passar uma URL.

### Só os scripts (sem agente)

```bash
python skills/website-checkup/scripts/sitecheck.py https://example.com --external --w3c
python skills/website-checkup/scripts/browsercheck.py https://example.com --from reports/example.com-<data>/sitecheck.json
```

## Requisitos

- Python 3.9 ou mais novo. O `sitecheck.py` usa só a biblioteca padrão.
- Para o `browsercheck.py`: `pip install playwright` e `python -m playwright install chromium firefox webkit`.
- Opcional: uma [chave gratuita da API do PageSpeed Insights](https://developers.google.com/speed/docs/insights/v5/get-started#APIKey) em `PSI_API_KEY`, para os Core Web Vitals de visitantes reais (a cota sem chave é compartilhada e costuma estar esgotada).

## Como funciona

1. **Escopo.** Descobre a fase (homologação ou no ar), o tipo de site, a lei de privacidade que se aplica e os seus interesses.
2. **`sitecheck.py`** rastreia até 60 páginas (configurável) e verifica robots.txt, sitemap, códigos de status, redirecionamentos, metadados, dados estruturados, Open Graph, imagens, links, tags, cabeçalhos de segurança e arquivos expostos. Opcional: validadores do W3C, PageSpeed Insights, links externos.
3. **`browsercheck.py`** abre as páginas em navegadores reais: nove larguras de 320 a 2560 px, erros no console, LCP e CLS de laboratório, quais rastreadores disparam antes de qualquer interação, a página sem JavaScript, a versão de impressão, o foco com a tecla Tab, o tamanho dos alvos de toque, as fontes, imagens grandes demais, uma varredura de acessibilidade com axe-core, as prévias de compartilhamento como aparecem no Facebook, LinkedIn, X e apps de mensagem (com guias de corte e a checagem de que nenhum texto ou logo é cortado), e uma passada em Chromium, Firefox e WebKit com perfis de celular e tablet. Salva capturas de tela e PDFs de impressão.
4. **Julgamento.** O agente olha as capturas e revisa o conteúdo com o agente `content-reviewer`: ortografia em todos os idiomas, checagem de fatos com fontes, autoria, títulos, textos alternativos, texto dos links, prontidão para busca por IA.
5. **Passos seus.** Lista o que precisa do seu login ou dos seus aparelhos, com o caminho exato ([HUMAN_STEPS.md](skills/website-checkup/HUMAN_STEPS.md)).
6. **Relatório.** `reports/<host>-<data>/REPORT.md`: um veredito, as correções de P0 a P3 com referências, o que passou, o que não deu para checar, sua lista de tarefas, as medições, e até cinco skills do [skills.sh](https://www.skills.sh) recomendadas conforme o site e os seus interesses ([RECOMMENDATIONS.md](skills/website-checkup/RECOMMENDATIONS.md)).

## Segurança

- Audite só sites seus ou que você tem permissão para testar. O crawler faz uma requisição por vez, com pausa curta, e procura arquivos expostos como `/.git/HEAD` e `/.env`. Ele lê o `robots.txt` para avaliá-lo, mas não obedece às regras `Disallow` no próprio rastreamento, porque está checando o seu site a seu pedido.
- O agente nunca faz login, nunca digita senha, nunca aceita banners de cookies ou termos e nunca envia formulários sem o seu aval.
- Ele não altera o site, a não ser que você peça correções no código do próprio site.
- O `browsercheck.py` carrega o axe-core do cdnjs na página testada; use `--no-axe` para pular.

## Acesso à rede e dados

Tudo o que o plugin executa é Python e Markdown legível neste repositório. Nada é minificado, e nada é enviado a lugar algum além dos serviços abaixo.

| Quando | Destino | O que é enviado |
|---|---|---|
| Sempre | O site que você pede para checar | Requisições HTTP comuns (páginas, robots.txt, sitemap, arquivos, e algumas sondagens como `/.git/HEAD` e `/.env` para detectar arquivos expostos), além de algumas requisições com o user agent dos robôs do Facebook, X e LinkedIn para conferir que as prévias de links não estão bloqueadas |
| `--external` | Os sites externos linkados nas páginas e outros hosts para onde o site aponta | Uma requisição HEAD ou GET por link; também segue redirecionamentos para outros hosts e baixa sitemaps e imagens `og:image` hospedados fora (sem a opção, eles são listados, não acessados) |
| `--w3c` | `validator.w3.org`, `jigsaw.w3.org` | As URLs das páginas validadas |
| `--psi` | `www.googleapis.com` (API do PageSpeed Insights) | A URL da página e a sua `PSI_API_KEY`, se houver |
| `browsercheck.py` | Todo terceiro que as páginas checadas carregam | O navegador abre cada página como um visitante, então as fontes, CDNs, conteúdos incorporados e tags de análise ou anúncios do próprio site rodam e podem registrar a visita |
| `browsercheck.py` | `cdnjs.cloudflare.com` | Baixa o axe-core 4.10.2 para dentro da página testada (pule com `--no-axe`) |
| Instalação, uma vez | `pypi.org` e a CDN do Playwright da Microsoft | `pip install playwright` e `python -m playwright install` baixam o Playwright e os navegadores; nada é instalado sem o seu aval |
| Revisão de conteúdo | Busca na web e as fontes citadas | Pesquisas sobre as afirmações do site |
| Recomendações | `www.skills.sh` | Acesso às páginas das skills sugeridas |

Relatórios, capturas de tela e PDFs ficam só na pasta `reports/` do seu computador. O plugin não coleta dados pessoais, não guarda nada remotamente, não tem telemetria, não altera configurações do Claude Code e não instala nada por conta própria.

## Estrutura do repositório

```
.claude-plugin/          plugin.json e marketplace.json
agents/                  website-auditor, content-reviewer
skills/website-checkup/
  SKILL.md               o fluxo que o agente segue
  CHECKLIST.md           97 checagens com prioridade e referências
  HUMAN_STEPS.md         Search Console, Bing, Cloudflare e outros passos do dono do site
  REPORT_TEMPLATE.md     estrutura do relatório final
  RECOMMENDATIONS.md     skills do skills.sh para sugerir por interesse
  scripts/sitecheck.py   crawler (só biblioteca padrão)
  scripts/browsercheck.py  checagens com Playwright
CLAUDE.md                instruções quando o repositório é aberto direto
```

## Como contribuir

Mantenha os códigos das checagens estáveis: os scripts, o relatório e o checklist dependem deles. Ao criar uma checagem, acrescente-a ao `CHECKLIST.md` com uma referência a uma fonte oficial e depois ao mapa `TITLES` do script que a executa.

## Licença

[MIT](LICENSE)
