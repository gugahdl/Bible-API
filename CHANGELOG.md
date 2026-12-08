# Changelog

🇧🇷 Português abaixo de cada versão. / English first, Portuguese below each version.

## 3.5.0

**English**
- New card option **Show verse image**: shows the day's verse art at the top of the card (a thumbnail in the compact style). Off by default.

**Português**
- Nova opção no card, **Mostrar imagem do versículo**: mostra a imagem do versículo do dia no topo do card (miniatura no estilo compacto). Vem desligada.

## 3.4.0

**English**
- The card is named "Bible - Verse of the Day" in the card picker.

**Português**
- O card se chama "Bíblia - Versículo do Dia" no seletor de cards.

## 3.3.2

**English**
- Card picker, "By entity" tab: pick the verse sensor or the verse image and the card is suggested under Community, in all three styles.
- The card's starting example uses this integration's sensor, not an old one with a similar name.
- The integration is listed as a service, so the button says "Add service" instead of "Add hub".

**Português**
- Seletor de cards, aba "Por entidade": escolha o sensor do versículo ou a imagem do versículo e o card aparece em Comunidade, nos três estilos.
- O exemplo inicial do card usa o sensor desta integração, e não um antigo com nome parecido.
- A integração aparece como serviço, então o botão diz "Adicionar serviço" em vez de "Adicionar hub".

## 3.3.1

**English**
- The integration's own page now shows its logo. `brand/` had only the icon, so that spot was empty.
- Integration icon: white cross above "BIBLE".
- The card is registered at startup, so it always shows in the card picker.

**Português**
- A página da integração agora mostra o logo. A pasta `brand/` só tinha o ícone, então esse espaço ficava vazio.
- Ícone da integração: cruz branca acima de "BIBLE".
- O card é registrado quando o HA inicia, então aparece sempre na lista de cards.

## 3.3.0

**English**
- **Verse image:** new image entity per version with YouVersion's art for the day (when there is one in your language), plus `image_url` / `image_attribution` on the sensor.
- **New action `verse_of_the_day.get_passage`:** returns any passage ("John 3:16", "Salmos 23", "1 Cor 13:4-7") with text, reference and copyright. Book names in English or Portuguese.
- **Voice (Assist):** blueprint to ask "what is the verse of the day?" or "read Psalm 23", in English or Portuguese.
- **Re-authenticate:** if YouVersion stops accepting your App Key, Home Assistant asks for a new one. Versions and entities stay the same.
- The same App Key can't be added twice (only a hash of the key is stored as the entry id).
- Clearer errors: "no versions" for a language without Bibles (HTTP 204), plus separate messages for "not permitted" (403) and "too many requests" (429).
- Changing the language under **Configure** reloads the list of versions for that language.
- Each version's sensor now has a stable id. Before, removing the first version handed its entity to another version. Existing entity ids are kept.
- `text`, `html` and `copyright` are no longer written to the history database.
- New `version` attribute (e.g. `NVI`).
- **Download diagnostics** with the App Key and verse text hidden.
- Card name and description in the card picker follow the browser language.
- README in Portuguese (`README.pt-BR.md`), privacy section, this changelog.
- Integration icon in `custom_components/verse_of_the_day/brand/` (shown by Home Assistant 2026.3 and later).

**Português**
- **Imagem do versículo:** nova entidade de imagem por versão com a arte do dia da YouVersion (quando houver no seu idioma), mais `image_url` / `image_attribution` no sensor.
- **Nova ação `verse_of_the_day.get_passage`:** retorna qualquer passagem ("João 3:16", "Salmos 23", "1 Co 13:4-7") com texto, referência e copyright. Livros em português ou inglês.
- **Voz (Assist):** blueprint para perguntar "qual é o versículo do dia?" ou "leia Salmos 23", em português ou inglês.
- **Reautenticar:** se a YouVersion parar de aceitar a sua App Key, o Home Assistant pede uma nova. Versões e entidades continuam iguais.
- A mesma App Key não pode ser adicionada duas vezes (só um hash da chave é guardado como id da entrada).
- Erros mais claros: "nenhuma versão" para idioma sem Bíblias (HTTP 204), e mensagens próprias para "sem permissão" (403) e "muitas requisições" (429).
- Trocar o idioma em **Configurar** recarrega a lista de versões daquele idioma.
- O sensor de cada versão agora tem um id estável. Antes, remover a primeira versão passava a entidade dela para outra versão. Os ids de entidade atuais são mantidos.
- `text`, `html` e `copyright` não são mais gravados no banco de histórico.
- Novo atributo `version` (ex.: `NVI`).
- **Baixar diagnóstico** com a App Key e o texto do versículo escondidos.
- Nome e descrição do card na lista de cards seguem o idioma do navegador.
- README em português (`README.pt-BR.md`), seção de privacidade, este changelog.
- Ícone da integração em `custom_components/verse_of_the_day/brand/` (aparece no Home Assistant 2026.3 ou mais novo).

## 3.2.0

**English**
- Built-in Lovelace card `custom:verse-of-the-day-card` with three styles (classic, elegant, compact) and a visual editor. No separate HACS plugin needed.

**Português**
- Card próprio `custom:verse-of-the-day-card` com três estilos (clássico, elegante, compacto) e editor visual. Não precisa de plugin separado no HACS.

## 3.1.0

**English**
- Fixed loading: the missing `helpers.py` was added.
- Uses the documented `/v1/verse-of-the-days/{day}` endpoint (old path kept as fallback).
- New `copyright` attribute with each version's publisher notice.
- New verse fetched right after midnight in Home Assistant's time zone; never shows yesterday's verse. New `date` attribute.
- Minimum Home Assistant 2024.11.0, Brazilian Portuguese UI, automated checks (hassfest, HACS, tests).

**Português**
- Corrigido o carregamento: o `helpers.py` que faltava foi adicionado.
- Usa o endereço documentado `/v1/verse-of-the-days/{day}` (o antigo fica como reserva).
- Novo atributo `copyright` com o aviso da editora de cada versão.
- Versículo novo buscado logo após a meia-noite no fuso do Home Assistant; nunca mostra o de ontem. Novo atributo `date`.
- Home Assistant mínimo 2024.11.0, interface em português do Brasil, verificações automáticas (hassfest, HACS, testes).

## 3.0.0

**English**
- Domain renamed from `youversion` to `verse_of_the_day`. See "Upgrading" in the README.

**Português**
- Domínio renomeado de `youversion` para `verse_of_the_day`. Veja "Atualizando" no README.
