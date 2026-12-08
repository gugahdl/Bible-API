<p align="center">
  <img src="https://raw.githubusercontent.com/gugahdl/Bible-API/main/logo.png" width="120" alt="Livro aberto">
</p>

# 📖 Versículo do Dia para Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/gugahdl/Bible-API/actions/workflows/validate.yml/badge.svg)](https://github.com/gugahdl/Bible-API/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

🇺🇸 **[Read in English](README.md)**

Mostra o versículo bíblico do dia no Home Assistant, na(s) versão(ões) da
Bíblia que você escolher (NVI, ARC, NIV, …). Coloque no painel, ouça em voz
alta com TTS ou receba no celular toda manhã.

É uma integração personalizada do [Home Assistant](https://www.home-assistant.io/)
que publica o versículo do dia como um sensor. Ela usa a **API da Plataforma
YouVersion** (`https://api.youversion.com/v1`) com uma App Key que você mesmo
pede direto à YouVersion.

É um projeto independente, feito por um hobbysta para uso pessoal e não
comercial. **Não** é um produto da empresa responsável por essa API e **não**
é distribuído, revisado nem suportado por ela.

---

## O que é (e o que não é)

- **É:** um pequeno código que chama uma API pública para desenvolvedores e
  mostra o resultado como um sensor do Home Assistant.
- **Não é:** um app, plugin ou integração oficial publicado ou apoiado pela
  YouVersion / Life.Church. Não existe parceria, patrocínio nem relação
  comercial de nenhum tipo.
- **Não** redistribui o texto bíblico: ele é buscado na hora com a *sua*
  App Key e mostrado só no seu Home Assistant. Os atributos de texto, HTML e
  copyright **não** são gravados no banco de histórico do Home Assistant
  (veja [Histórico](#histórico)).
- **Atribuição:** *Escrituras fornecidas pela YouVersion.* O aviso de
  copyright de cada versão da Bíblia fica no atributo `copyright` do sensor.
  Mostre-o junto com o versículo (os exemplos abaixo já fazem isso). O uso da
  API está sujeito aos [Termos de Uso da YouVersion](https://platform.youversion.com/terms).

Se algo neste repositório ou na documentação parecer um lançamento oficial,
é um erro. Por favor, abra uma issue.

---

## Requisitos

- Home Assistant **2024.11.0** ou mais novo
- [HACS](https://hacs.xyz/)
- A sua própria **App Key** gratuita da API da Plataforma YouVersion

### Como conseguir a App Key (direto com a YouVersion; este projeto não emite chaves)

1. Acesse <https://developers.youversion.com> e entre com (ou crie) uma conta
   YouVersion.
2. Registre um aplicativo. Qualquer nome serve, é só um rótulo no seu painel
   de desenvolvedor.
3. Aceite as licenças das versões da Bíblia que você quer usar.
4. Copie a **App Key** mostrada para esse aplicativo.

> Não tem relação com o antigo "Developer Token" da plataforma anterior da
> YouVersion, que foi desativada. Só funciona a App Key da plataforma atual.

---

## Instalação (HACS)

[![Abrir o Home Assistant e este repositório no HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=gugahdl&repository=Bible-API&category=integration)

O botão acima adiciona o repositório ao HACS com um clique. Ou manualmente:

1. No HACS, abra o menu de três pontos → **Repositórios personalizados**.
2. Adicione `https://github.com/gugahdl/Bible-API` com a categoria
   **Integração**.
3. Procure **Bible Verse of the Day** no HACS e baixe.
4. **Reinicie o Home Assistant.**
5. Vá em **Configurações → Dispositivos e serviços → Adicionar integração**
   e procure **Bible Verse of the Day**, ou use este botão:

   [![Abrir o Home Assistant e começar a configurar a integração.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=verse_of_the_day)

6. Cole a sua **App Key** e escolha um **idioma** (ex.: `por`, `eng`, `spa`).
7. Escolha **uma ou mais versões da Bíblia** na lista. Só aparecem as versões
   liberadas para a sua App Key naquele idioma.

Cada versão escolhida vira um dispositivo com o seu próprio sensor (ex.: um
para NVI, outro para ARC). Adicione ou remova versões quando quiser pelo
botão **Configurar** da integração. A App Key só é pedida uma vez, no passo 6.

---

## Os sensores

É criado um sensor por versão, com nomes como
**`sensor.nvi_verse_of_the_day`** ou **`sensor.arc_verse_of_the_day`**
(confira os nomes exatos em *Ferramentas de desenvolvedor → Estados*).

- **Estado:** a referência curta, ex.: `João 3:16`. Fica abaixo do limite de
  255 caracteres do Home Assistant.

| Atributo | Exemplo | Observação |
|---|---|---|
| `text` | `Porque Deus tanto amou o mundo…` | versículo em texto puro, na versão daquele dispositivo |
| `html` | `<div>…</div>` | versão em HTML; pode ser `null` |
| `reference` | `João 3:16` | no idioma da versão |
| `passage_id` | `JHN.3.16` | código USFM da passagem |
| `day` | `240` | dia do ano (1–366) do versículo |
| `date` | `2026-08-28` | data local (fuso do Home Assistant) do versículo |
| `version_id` | `129` | id da versão da Bíblia daquele dispositivo |
| `version` | `NVI` | nome curto da versão |
| `image_url` | `https://…/1080x1920.jpg` | arte do versículo do dia, quando houver |
| `image_attribution` | `© YouVersion` | crédito da arte; mostre junto com a imagem |
| `copyright` | `Copyright © …` | aviso de copyright da editora para aquela versão. **Mostre junto com o versículo** |
| `url` | `https://www.bible.com/bible/129/JHN.3.16` | abre o versículo no bible.com |

> Um atributo `null` aparece como o texto `None` nos templates. Proteja com
> um valor padrão no Jinja:
>
> ```jinja
> {{ state_attr('sensor.nvi_verse_of_the_day', 'text') | default('indisponível', true) }}
> ```

---

## Painel: card próprio

A integração já traz o próprio card e carrega ele sozinha, então não precisa
instalar nada a mais pelo HACS. Edite um painel, clique em **Adicionar
card**, procure **Versículo do Dia**, escolha o sensor e um estilo. Ou cole
este YAML:

```yaml
type: custom:verse-of-the-day-card
entity: sensor.nvi_verse_of_the_day
style: elegant        # classic | elegant | compact
show_link: true       # link "abrir na Bíblia"
show_copyright: true  # linha de copyright da versão
show_image: false     # imagem do versículo do dia (quando o YouVersion tem)
```

| Estilo | Aparência |
|---|---|
| `classic` | Card simples nas cores do seu tema, versículo grande em itálico. |
| `elegant` | Degradê azul/roxo, versículo com serifa, referência em dourado. |
| `compact` | Uma linha com ícone, bom para painel de celular. Tocar abre os detalhes. |

O card aparece em português ou inglês conforme o idioma do seu Home
Assistant. Depois de atualizar a integração, recarregue o navegador (ou limpe
o cache) se o card não aparecer de primeira.

## Painel: card Markdown

```yaml
type: markdown
content: |
  {% set s = 'sensor.nvi_verse_of_the_day' %}
  ## 📖 Versículo do Dia
  {% if state_attr(s, 'text') %}
  > {{ state_attr(s, 'text') }}

  **— {{ state_attr(s, 'reference') }}**  ·  [bible.com]({{ state_attr(s, 'url') }})

  <sub>{{ state_attr(s, 'copyright') | default('', true) }}</sub>
  {% else %}
  _Indisponível no momento._
  {% endif %}
```

---

## Automação: notificação diária

```yaml
automation:
  - alias: Notificação do versículo do dia
    triggers:
      - trigger: time
        at: "08:00:00"
    actions:
      - action: notify.mobile_app_meu_celular
        data:
          title: "Versículo do Dia"
          message: >
            {{ state_attr('sensor.nvi_verse_of_the_day', 'text') | default('indisponível', true) }}
            ({{ states('sensor.nvi_verse_of_the_day') }})
            {{ state_attr('sensor.nvi_verse_of_the_day', 'copyright') | default('', true) }}
```

> `triggers:` / `trigger:` / `actions:` / `action:` são a sintaxe atual
> (Home Assistant 2024.10+). YAML antigo com `platform:` e `service:` ainda
> funciona.

---

## Ouvir em voz alta (TTS)

```yaml
automation:
  - alias: Ler o versículo do dia
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: tts.speak
        target:
          entity_id: tts.home_assistant_cloud
        data:
          media_player_entity_id: media_player.cozinha
          message: >
            {{ states('sensor.nvi_verse_of_the_day') }}.
            {{ state_attr('sensor.nvi_verse_of_the_day', 'text') }}
```

Use a sua entidade de TTS (ex.: `tts.google_translate_pt_br`) e o seu alto-falante.

---

## Imagem do versículo

Quando a YouVersion tem uma arte do versículo do dia no seu idioma, cada
versão ganha uma entidade de **imagem** (ex.: `image.nvi_imagem_do_versiculo`)
com essa figura. Alguns dias ou idiomas não têm arte; aí a entidade fica
indisponível. O atributo `attribution` traz o crédito (ex.: `© YouVersion`):
mostre junto com a imagem. O sensor também tem o atributo `image_url`.

```yaml
type: picture-entity
entity: image.nvi_imagem_do_versiculo
show_state: false
```

---

## Ação: buscar qualquer passagem

`verse_of_the_day.get_passage` retorna qualquer passagem em uma versão que
você acompanha. Os livros podem ser escritos em português ou inglês, por
extenso ou abreviados: `João 3:16`, `Salmos 23`, `1 Co 13:4-7`, `Sl 23:1-6`,
ou um código USFM como `JHN.3.16`. Intervalos de versículos precisam ficar
dentro de um capítulo.

```yaml
script:
  salmo_23:
    sequence:
      - action: verse_of_the_day.get_passage
        data:
          passage: "Salmos 23"
          version: NVI      # opcional: nome curto ou id de uma versão acompanhada
        response_variable: passagem
      - action: notify.mobile_app_meu_celular
        data:
          title: "{{ passagem.reference }}"
          message: "{{ passagem.text }} {{ passagem.copyright }}"
```

Campos da resposta: `reference`, `text`, `passage_id`, `version`,
`version_id`, `copyright`, `url`. Teste em **Ferramentas de desenvolvedor →
Ações**.

---

## Voz (Assist)

Importe o blueprint, escolha o sensor do versículo e salve:

[![Importar o blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fgugahdl%2FBible-API%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fverse_of_the_day%2Fassist.yaml)

Depois pergunte ao Assist, em português ou inglês:

- "Qual é o versículo do dia?" / "What is the verse of the day?"
- "Leia Salmos 23" / "Read Psalm 23"

A resposta termina com o copyright da versão (dá para desligar no
blueprint, mas mantenha ligado se outras pessoas puderem ouvir).

---

## Como funciona

- **Versículo novo à meia-noite local.** Uns 10 segundos depois da
  meia-noite, no fuso configurado no Home Assistant (**Configurações →
  Sistema → Geral**), a integração busca o versículo do novo dia. Se o
  relógio ou o fuso do servidor estiver errado, o versículo vira na hora
  errada; confira essa configuração primeiro.
- **Três passos por versão:** qual passagem é o versículo de hoje → o texto
  (puro e HTML) na sua versão → o aviso de copyright da versão (buscado uma
  vez).
- **Checagem de hora em hora.** Depois que o versículo do dia foi carregado,
  a checagem não chama a API. Ela só age se a busca da meia-noite falhou:
  aí tenta de novo a cada hora até conseguir.
- **Nunca o versículo de ontem.** Se a API estiver fora no dia novo, o sensor
  mostra `unavailable` (indisponível) em vez do versículo antigo. No mesmo
  dia, uma nova tentativa que falhe mantém o versículo de hoje na tela.
- **Por que o texto é um atributo:** o Home Assistant limita o estado a 255
  caracteres e alguns versículos são maiores. Por isso o estado é a
  referência e o texto fica no atributo `text`.

---

## Atribuição (leia, por favor)

Versões como NVI e ARC têm direitos autorais das editoras. Onde você mostrar
o texto do versículo (painel, notificação, tela), mostre também:

1. o aviso de **copyright** da versão (atributo `copyright`), e
2. se possível, um link para o versículo (atributo `url`).

Os exemplos acima já fazem as duas coisas. Algumas versões são de domínio
público; nesses casos o atributo `copyright` informa isso.

---

## Histórico

Os atributos `text`, `html` e `copyright` nunca são gravados no banco de
histórico do Home Assistant; só a referência (o estado) e os atributos
pequenos. Os painéis continuam mostrando tudo.

Para deixar os sensores totalmente fora do histórico, adicione ao
`configuration.yaml`:

```yaml
recorder:
  exclude:
    entity_globs:
      - sensor.*_verse_of_the_day
```

---

## Privacidade e a sua App Key

- A sua App Key fica guardada só no seu Home Assistant, como as credenciais
  de qualquer integração. Ela é enviada apenas para `api.youversion.com`.
- **Baixar diagnóstico** (na página da integração) esconde a App Key e o
  texto do versículo, então o arquivo pode ser anexado a uma issue com
  segurança.
- Se a chave parar de funcionar (HTTP 401), o Home Assistant mostra um aviso
  de **Reautenticar**: cole uma chave nova ali, e suas versões e entidades
  continuam iguais.
- Pense bem antes de expor esses sensores a um agente de conversa com IA
  (Assist com LLM): o agente enviaria o texto licenciado para esse provedor.

---

## Solução de problemas

| Sintoma | Causa / solução |
|---|---|
| **Não foi possível conectar à API da YouVersion** | Confira se a integração está na **v2.0.0 ou mais nova**: um endereço antigo, que este projeto usava, não existe mais. Atualize pelo HACS e reinicie. |
| **Aviso "Reautenticar" nas Configurações** | A YouVersion não aceita mais a sua App Key. Clique no aviso e cole uma chave nova. |
| **A App Key funciona, mas não tem permissão para listar Bíblias** | O seu app no portal de desenvolvedores ainda não aceitou nenhuma licença de Bíblia. Aceite as licenças das versões que quer usar. |
| **Esta App Key já está configurada** | Cada App Key pode ser adicionada uma vez. Adicione mais versões pelo botão **Configurar** daquela entrada. |
| **App Key da YouVersion inválida** | Chave errada, ou um "Developer Token" antigo da API desativada. Pegue uma App Key em <https://developers.youversion.com>. |
| **O botão Configurar mostra erro / formulário em branco** | O Home Assistant é mais antigo que **2024.11.0**. Atualize o Home Assistant. |
| **Atributo `copyright` vazio** | A busca do copyright falhou temporariamente; ela é repetida na próxima checagem de hora em hora. |
| **Nenhuma versão da Bíblia foi retornada** | O código de idioma não trouxe nada para a sua App Key. Tente a forma de 2 letras (`en`, `pt`, `es`) no campo de idioma, ou libere mais Bíblias para o seu app no portal. |
| **Uma das versões já está sendo acompanhada...** | Você escolheu uma versão que outra entrada já acompanha. Escolha outra, ou edite aquela entrada. |
| **O versículo vira na hora errada** | O fuso horário do Home Assistant está errado. Corrija em **Configurações → Sistema → Geral**. |
| O sensor fica `unavailable` de manhã | A busca da meia-noite falhou (API fora, limite de requisições, sem internet). Ela tenta de novo a cada hora sozinha. Veja em **Configurações → Sistema → Logs** (filtre por `verse_of_the_day`). |

---

## Atualizando de uma versão antiga deste projeto

Versões anteriores à **3.0.0** usavam a pasta/domínio `youversion` (o nome da
API usada, não um nome de produto nosso). Ele foi trocado para
`verse_of_the_day` para o projeto não ser identificado pelo nome daquela
empresa. O Home Assistant trata isso como outra integração, então:

1. Remova as entradas antigas em **Configurações → Dispositivos e serviços**
   (com nome "YouVersion...").
2. No HACS, remova o repositório personalizado deste projeto e adicione de
   novo (mesmo endereço), para ele pegar a pasta nova.
3. Reinicie o Home Assistant.
4. Adicione a integração de novo, como descrito acima (App Key + versões).
   Escolhendo as mesmas versões de antes, os mesmos ids de entidade voltam.

---

## Licença

[MIT](LICENSE). O texto bíblico pertence à YouVersion e às respectivas
editoras, e é usado conforme os Termos de Uso da YouVersion.
