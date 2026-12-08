# Changelog

🇧🇷 Português abaixo de cada versão. / English first, Portuguese below each version.

## 1.0.0

First stable release. Earlier test releases (2.x and 3.x) were removed; everything they had is here.

**English**
- **Verse of the day sensor** for each Bible version you pick, with `text`, `reference`, `url`, `copyright`, `version`, `date`, `image_url` and `image_attribution` attributes. Uses YouVersion's `/v1/verse-of-the-days/{day}` endpoint.
- New verse right after midnight in Home Assistant's time zone; it never shows yesterday's verse. If the fetch fails, it retries every hour.
- **Several versions in one entry:** add or remove versions under **Configure**, without typing the App Key again. Changing the language there reloads its versions.
- **Verse image:** an image entity per version with YouVersion's art for the day, when there is one in your language.
- **Built-in card** `custom:verse-of-the-day-card`, named "Bible - Verse of the Day" in the card picker. Three styles (elegant, classic, compact), visual editor, options for the Bible link, copyright and verse image. Shows under Community in both picker tabs: "By card", and "By entity" when you pick the verse sensor or image. No separate HACS plugin needed.
- **Action `verse_of_the_day.get_passage`:** returns any passage ("John 3:16", "Psalm 23", "1 Cor 13:4-7") with text, reference and copyright. Book names in English or Portuguese.
- **Voice (Assist):** blueprint to ask "what is the verse of the day?" or "read Psalm 23".
- **Re-authenticate:** if YouVersion stops accepting your App Key, Home Assistant asks for a new one. The same App Key can't be added twice (only a hash of it is stored).
- Clear errors for an invalid key, no versions for a language (HTTP 204), not permitted (403) and too many requests (429).
- **Download diagnostics** with the App Key and verse text hidden. `text`, `html` and `copyright` are not written to the history database.
- Listed as a service ("Add service"). Integration icon and logo in `brand/` (Home Assistant 2026.3 or newer).
- Interface, card and README in English and Brazilian Portuguese. Minimum Home Assistant 2024.11.0. Automated checks: hassfest, HACS and tests.
- Moving from the old `youversion` domain: see "Upgrading" in the README.

**Português**
- **Sensor do versículo do dia** para cada versão da Bíblia que você escolher, com os atributos `text`, `reference`, `url`, `copyright`, `version`, `date`, `image_url` e `image_attribution`. Usa o endereço `/v1/verse-of-the-days/{day}` da YouVersion.
- Versículo novo logo depois da meia-noite no fuso do Home Assistant; nunca mostra o de ontem. Se a busca falhar, tenta de novo a cada hora.
- **Várias versões numa entrada:** adicione ou remova versões em **Configurar**, sem digitar a App Key de novo. Trocar o idioma ali recarrega as versões dele.
- **Imagem do versículo:** uma entidade de imagem por versão com a arte do dia da YouVersion, quando houver no seu idioma.
- **Card próprio** `custom:verse-of-the-day-card`, chamado "Bíblia - Versículo do Dia" no seletor de cards. Três estilos (elegante, clássico, compacto), editor visual, opções para link da Bíblia, copyright e imagem do versículo. Aparece em Comunidade nas duas abas do seletor: "Por cartão", e "Por entidade" quando você escolhe o sensor ou a imagem do versículo. Não precisa de plugin separado no HACS.
- **Ação `verse_of_the_day.get_passage`:** retorna qualquer passagem ("João 3:16", "Salmos 23", "1 Co 13:4-7") com texto, referência e copyright. Livros em português ou inglês.
- **Voz (Assist):** blueprint para perguntar "qual é o versículo do dia?" ou "leia Salmos 23".
- **Reautenticar:** se a YouVersion parar de aceitar a sua App Key, o Home Assistant pede uma nova. A mesma App Key não pode ser adicionada duas vezes (só um hash dela é guardado).
- Erros claros para chave inválida, idioma sem versões (HTTP 204), sem permissão (403) e muitas requisições (429).
- **Baixar diagnóstico** com a App Key e o texto do versículo escondidos. `text`, `html` e `copyright` não são gravados no banco de histórico.
- Aparece como serviço ("Adicionar serviço"). Ícone e logo da integração em `brand/` (Home Assistant 2026.3 ou mais novo).
- Interface, card e README em inglês e português do Brasil. Home Assistant mínimo 2024.11.0. Verificações automáticas: hassfest, HACS e testes.
- Vindo do domínio antigo `youversion`: veja "Atualizando" no README.
