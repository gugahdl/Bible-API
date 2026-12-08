<p align="center">
  <img src="https://raw.githubusercontent.com/gugahdl/Bible-API/main/logo.png" width="120" alt="Open book">
</p>

# 📖 Bible Verse of the Day for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/gugahdl/Bible-API/actions/workflows/validate.yml/badge.svg)](https://github.com/gugahdl/Bible-API/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

🇧🇷 **[Leia em português](README.pt-BR.md)**

Shows the Bible verse of the day in Home Assistant, in the Bible version(s)
you choose (NVI, ARC, NIV, …). Put it on a dashboard, read it aloud with
TTS, or send it to your phone every morning.

A [Home Assistant](https://www.home-assistant.io/) custom integration that
publishes a daily Bible verse as a sensor. It works by calling the
**YouVersion Platform API** (`https://api.youversion.com/v1`) with an App Key
you request yourself directly from YouVersion.

This is an independent project built by a hobbyist for personal, non-commercial
use. It is **not** a product of, and is **not distributed, reviewed, or
supported by**, the company behind that API.

---

## What this is (and isn't)

- **Is:** a small piece of code that calls a public developer API and shows
  the result as a Home Assistant sensor.
- **Is not:** an official app, plugin, or integration published or endorsed by
  YouVersion / Life.Church. There is no partnership, sponsorship, or business
  relationship of any kind.
- **Does not** redistribute Bible text — it is fetched live with *your own*
  App Key and shown only in your own Home Assistant instance. The verse text,
  HTML and copyright attributes are **not** written to Home Assistant's
  history database (see [History](#history)).
- **Attribution:** *Scripture provided by YouVersion.* Each Bible version's
  own copyright notice is exposed in the sensor's `copyright` attribute —
  show it next to the verse (the examples below do). Use of the API is
  subject to [YouVersion's Terms of Use](https://platform.youversion.com/terms).

If anything in this repository or its documentation ever reads as if it were
an official release, that's a mistake — please open an issue.

---

## Requirements

- Home Assistant **2024.11.0** or newer
- [HACS](https://hacs.xyz/)
- Your own, free **App Key** for the YouVersion Platform API

### Getting an App Key (from YouVersion directly — this project has nothing to do with issuing it)

1. Go to <https://developers.youversion.com> and sign in with (or create) a
   YouVersion account.
2. Register an application — any name works, it's just a label in your own
   developer dashboard.
3. Accept the licenses for the Bible versions you want to use.
4. Copy the **App Key** shown for that application.

> This is unrelated to the old "Developer Token" from YouVersion's previous,
> now-retired API platform. Only an App Key from the current platform works
> here.

---

## Installation (HACS)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=gugahdl&repository=Bible-API&category=integration)

The button above adds the repository to HACS in one click. Or by hand:

1. In HACS, open the three‑dot menu → **Custom repositories**.
2. Add `https://github.com/gugahdl/Bible-API` with category **Integration**.
3. Search HACS for **Bible Verse of the Day** and download it.
4. **Restart Home Assistant.**
5. Go to **Settings → Devices & services → Add integration** and search for
   **Bible Verse of the Day**, or use this button:

   [![Open your Home Assistant instance and start setting up the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=verse_of_the_day)

6. Paste your **App Key** and pick a **language** (e.g. `por`, `eng`, `spa`).
7. Pick **one or more Bible versions** from the list — only versions enabled
   for your App Key in that language are shown.

Each version you pick becomes its own device with its own sensor (e.g. one
for NVI, one for ARC). Add or remove versions any time from this
integration's **Configure** button — you only enter the App Key once, at
step 6.

---

## The sensors

One sensor is created per tracked version, named e.g.
**`sensor.nvi_verse_of_the_day`** or **`sensor.arc_verse_of_the_day`**
(confirm the exact entity ids under *Developer tools → States*).

- **State:** the short reference, e.g. `John 3:16` — kept under Home
  Assistant's 255‑character state limit.

| Attribute | Example | Notes |
|---|---|---|
| `text` | `For God so loved the world…` | plain‑text verse in that device's version |
| `html` | `<div>…</div>` | HTML rendering; can be `null` |
| `reference` | `John 3:16` | localized to the version's language |
| `passage_id` | `JHN.3.16` | USFM id of the passage |
| `day` | `240` | day of the year (1–366) the verse belongs to |
| `date` | `2026-08-28` | local date (Home Assistant time zone) of the verse |
| `version_id` | `129` | id of that device's Bible version |
| `version` | `NVI` | short name of that version |
| `image_url` | `https://…/1080x1920.jpg` | the day's verse art, when there is one |
| `image_attribution` | `© YouVersion` | credit line for the art — show it with the picture |
| `copyright` | `Copyright © …` | the publisher's copyright notice for that version — **display it with the verse** |
| `url` | `https://www.bible.com/bible/129/JHN.3.16` | opens the verse on bible.com |

> A `null` attribute renders as the literal string `None` in templates. Guard
> it with a Jinja default:
>
> ```jinja
> {{ state_attr('sensor.nvi_verse_of_the_day', 'text') | default('unavailable', true) }}
> ```

---

## Lovelace — built-in card

The integration ships its own card and loads it for you, so there's nothing
extra to install from HACS. Edit a dashboard, click **Add card**, search for
**Verse of the Day**, pick the sensor and a style. Or paste this YAML:

```yaml
type: custom:verse-of-the-day-card
entity: sensor.nvi_verse_of_the_day
style: elegant        # classic | elegant | compact
show_link: true       # "open in the Bible" link
show_copyright: true  # the Bible version's copyright line
show_image: false     # the day's verse art (when YouVersion has one)
```

| Style | Looks like |
|---|---|
| `classic` | Plain card in your theme's colours, large italic verse. |
| `elegant` | Blue/purple gradient, serif verse, reference in gold. |
| `compact` | One row with an icon, good for phone dashboards. Tap opens details. |

After updating the integration, refresh the browser (or clear its cache)
if the card doesn't show up straight away.

## Lovelace — Markdown card

```yaml
type: markdown
content: |
  {% set s = 'sensor.nvi_verse_of_the_day' %}
  ## 📖 Verse of the Day
  {% if state_attr(s, 'text') %}
  > {{ state_attr(s, 'text') }}

  **— {{ state_attr(s, 'reference') }}**  ·  [bible.com]({{ state_attr(s, 'url') }})

  <sub>{{ state_attr(s, 'copyright') | default('', true) }}</sub>
  {% else %}
  _Currently unavailable._
  {% endif %}
```

---

## Automation — daily notification

```yaml
automation:
  - alias: Verse of the Day notification
    triggers:
      - trigger: time
        at: "08:00:00"
    actions:
      - action: notify.mobile_app_my_phone
        data:
          title: "Verse of the Day"
          message: >
            {{ state_attr('sensor.nvi_verse_of_the_day', 'text') | default('unavailable', true) }}
            ({{ states('sensor.nvi_verse_of_the_day') }})
            {{ state_attr('sensor.nvi_verse_of_the_day', 'copyright') | default('', true) }}
```

> The `triggers:` / `trigger:` / `actions:` / `action:` keys are the current
> syntax (Home Assistant 2024.10+). Older YAML using `platform:` and
> `service:` still works.

---

## Read it aloud (TTS)

```yaml
automation:
  - alias: Read the verse of the day
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: tts.speak
        target:
          entity_id: tts.home_assistant_cloud
        data:
          media_player_entity_id: media_player.kitchen
          message: >
            {{ states('sensor.nvi_verse_of_the_day') }}.
            {{ state_attr('sensor.nvi_verse_of_the_day', 'text') }}
```

Use your own TTS entity (e.g. `tts.google_translate_pt_br`) and speaker.

---

## Verse image

When YouVersion has art for the day's verse in your language, each version
gets an **image** entity (e.g. `image.nvi_verse_image`) with that picture.
Some days or languages have no art; then the entity is unavailable. The
`attribution` attribute holds the credit line (e.g. `© YouVersion`): show it
with the picture. The sensor also exposes `image_url`.

```yaml
type: picture-entity
entity: image.nvi_verse_image
show_state: false
```

---

## Action: get any passage

`verse_of_the_day.get_passage` returns any passage in a version you track.
Book names work in English or Portuguese, full or short: `John 3:16`,
`Salmos 23`, `1 Cor 13:4-7`, `Sl 23:1-6`, or a USFM id like `JHN.3.16`.
Verse ranges must stay inside one chapter.

```yaml
script:
  psalm_23:
    sequence:
      - action: verse_of_the_day.get_passage
        data:
          passage: "Psalm 23"
          version: NVI      # optional: short name or id of a tracked version
        response_variable: passage
      - action: notify.mobile_app_my_phone
        data:
          title: "{{ passage.reference }}"
          message: "{{ passage.text }} {{ passage.copyright }}"
```

Response fields: `reference`, `text`, `passage_id`, `version`, `version_id`,
`copyright`, `url`. Try it under **Developer tools → Actions**.

---

## Voice (Assist)

Import the blueprint, pick your verse sensor, and save:

[![Import the blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fgugahdl%2FBible-API%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fverse_of_the_day%2Fassist.yaml)

Then ask Assist, in English or Portuguese:

- "What is the verse of the day?" / "Qual é o versículo do dia?"
- "Read Psalm 23" / "Leia Salmos 23"

The answer ends with the version's copyright (you can turn that off in the
blueprint, but please keep it on if others can hear it).

---

## How it works

- **New verse at your midnight.** About 10 seconds after midnight, in the
  time zone set in Home Assistant (**Settings → System → General**), the
  integration asks for the new day's verse. If your server's clock or time
  zone is wrong, the verse will flip at the wrong hour, so check that
  setting first.
- **Three steps per version:** which passage is today's verse → its text
  (plain and HTML) in your version → the version's copyright notice (fetched
  once).
- **Hourly safety check.** Once today's verse is loaded, the hourly check
  makes no API call. It only matters if the midnight fetch failed: then it
  retries every hour until it works.
- **Never yesterday's verse.** If the API is down on a new day, the sensor
  shows `unavailable` instead of the old verse. During the same day, a
  failed retry keeps today's verse on screen.
- **Why the text is an attribute:** Home Assistant limits a state to 255
  characters and some verses are longer, so the state is the reference and
  the text is the `text` attribute.

---

## Attribution (please read)

Bible versions such as NVI or ARC are copyrighted by their publishers.
Wherever you show the verse text — a dashboard, a notification, a screen —
also show:

1. the version's **copyright** notice (the `copyright` attribute), and
2. ideally a link to the verse (the `url` attribute).

The dashboard example above already does both. Some versions are public
domain; for those the `copyright` attribute says so.

---

## History

The `text`, `html` and `copyright` attributes are never written to Home
Assistant's history database; only the reference (the state) and the small
attributes are. Your dashboards still show everything.

To leave the sensors out of history entirely, add to `configuration.yaml`:

```yaml
recorder:
  exclude:
    entity_globs:
      - sensor.*_verse_of_the_day
```

---

## Privacy and your App Key

- Your App Key is stored only in your Home Assistant, like any other
  integration's credentials. It's sent only to `api.youversion.com`.
- **Download diagnostics** (on the integration's page) hides the App Key and
  the verse text, so the file is safe to attach to an issue.
- If the key stops working (HTTP 401), Home Assistant shows a
  **Re-authenticate** prompt: paste a new key there and your versions and
  entities stay the same.
- Think twice before exposing these sensors to an AI conversation agent
  (Assist with an LLM): the agent would send the licensed text to that
  provider.

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| **Could not connect to the YouVersion API** | Make sure the integration is on **v2.0.0 or newer** — an earlier, unrelated API host this project used to call no longer exists. Update via HACS and restart. |
| **Configure button shows an error / blank form** | Home Assistant is older than **2024.11.0**. Update Home Assistant. |
| **`copyright` attribute is empty** | The copyright lookup failed temporarily; it is retried on the next hourly update. |
| **"Re-authenticate" prompt in Settings** | YouVersion stopped accepting your App Key. Click it and paste a new key. |
| **The App Key works, but isn't allowed to list Bibles** | Your app on the developer portal hasn't accepted any Bible license yet. Accept the licenses for the versions you want. |
| **This App Key is already set up** | Each App Key can be added once. Add more versions from that entry's **Configure** button. |
| **Invalid YouVersion App Key** | Wrong key, or an old "Developer Token" from the retired API. Get an App Key at <https://developers.youversion.com>. |
| **No Bible versions were returned** | The language code returned nothing for your App Key. Try the 2‑letter form (`en`, `pt`, `es`) in the language field, or enable more Bibles for your app on the developer portal. |
| **This Bible version is already tracked...** | You picked a version another entry already tracks. Pick a different one, or edit that other entry instead. |
| **Verse changes at the wrong hour** | Home Assistant's time zone is wrong. Fix it in **Settings → System → General**. |
| Sensor is `unavailable` in the morning | The midnight fetch failed (API down, rate limit, no internet). It retries every hour on its own. Check **Settings → System → Logs** (filter `verse_of_the_day`). |

---

## Upgrading from an older release of this project

Versions before **3.0.0** used the folder/domain name `youversion` (matching
the API this project talks to, not any product name of ours). That has been
renamed to `verse_of_the_day` so the project isn't identified by that
company's name. Home Assistant treats this as a different integration, so:

1. Remove the old entries under **Settings → Devices & services** (they'll be
   named "YouVersion...").
2. In HACS, remove the custom repository for this project, then add it again
   (same URL) so it picks up the new folder cleanly.
3. Restart Home Assistant.
4. Add the integration again as described above (App Key + versions) —
   picking the same versions you had before restores the same entity ids.

---

## License

[MIT](LICENSE). Bible text belongs to YouVersion and the respective
publishers and is used under YouVersion's Terms of Use.
