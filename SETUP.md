# Einrichtung: Konten und Schlüssel (Schritt für Schritt)

Die Pipeline läuft komplett auf GitHub Actions (gratis, weil das Repo öffentlich ist).
Alle Schlüssel kommen als **Repository Secrets** in GitHub:
`github.com/jeremy-ruiz/YT-Shorts` → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.

Du kannst Schritt für Schritt vorgehen: Jede Plattform ohne Schlüssel wird einfach übersprungen.

| # | Was | Wofür | Kosten | Zeit |
|---|-----|-------|--------|------|
| 1 | Nichts (läuft über dein Claude-Abo) | Agenten Trend-Scout, Story-Writer, Sound-Designer | 0 CHF, zählt zum Nutzungslimit deines Abos | – |
| 2 | YouTube API-Schlüssel | Trend-Analyse | gratis | 5 Min. |
| 3 | YouTube Upload-Zugang | Posten auf YouTube | gratis, Prüfung (Audit) durch YouTube dauert Tage bis Wochen | 15 Min. + Wartezeit |
| 4 | Meta (Facebook-Seite + Instagram) | Posten auf Instagram und Facebook | gratis | 30 Min. |
| 5 | TikTok-App | Posten auf TikTok | gratis, Prüfung durch TikTok dauert Tage bis Wochen | 30 Min. + Wartezeit |
| 6 | Snapchat | – | keine offene Schnittstelle, bleibt Handarbeit | – |

---

## 1. Claude (über dein Abo, nichts einzurichten)

Eine **geplante Aufgabe in Claude** startet mehrmals am Tag eine Claude-Sitzung. Sie macht die Arbeit von
Trend-Scout, Story-Writer und Sound-Designer nach `prompts/agents/autopilot_session.md` und pusht das Skript;
GitHub öffnet daraus das Freigabe-Issue. Das kostet nichts extra, zählt aber zum Nutzungslimit deines Abos
und läuft nur, solange das Abo aktiv ist. Die geplante Aufgabe findest du in Claude unter *Geplante Aufgaben*.

*Alternative ohne Abo-Limit:* Secret **`ANTHROPIC_API_KEY`** (console.anthropic.com, Guthaben nötig,
ca. 0.40 CHF pro Folge mit Opus). Dann laufen die drei Agenten direkt in GitHub Actions; die geplante
Aufgabe in Claude kann man dann löschen. Modell über die Variable `CLAUDE_MODEL`
(`claude-opus-5-5`, `claude-sonnet-5-5` oder `claude-haiku-5-5`).

## 2. YouTube API-Schlüssel (für die Trend-Analyse)

1. **console.cloud.google.com** → oben **Projekt erstellen** (z. B. „Brickhollow“).
2. **APIs & Dienste** → **Bibliothek** → „YouTube Data API v3“ → **Aktivieren**.
3. **APIs & Dienste** → **Anmeldedaten** → **Anmeldedaten erstellen** → **API-Schlüssel**.
   Bei *Schlüssel einschränken* → *API-Einschränkungen* → nur „YouTube Data API v3“.
4. GitHub-Secret **`YT_API_KEY`** = dieser Schlüssel.

Ein Durchlauf braucht ca. 600 von 10'000 Gratis-Einheiten pro Tag. Ohne diesen Schlüssel recherchiert
Claude die Trends per Websuche, mit ihm sind die Zahlen genauer.

## 3. YouTube Upload-Zugang

Im selben Google-Cloud-Projekt:

1. **APIs & Dienste** → **OAuth-Zustimmungsbildschirm**: Typ *Extern*, App-Name „Brickhollow Uploader“,
   deine E-Mail. Unter **Testnutzer** das Google-Konto des Kanals hinzufügen.
   Danach **App veröffentlichen** (Status „In Produktion“), sonst läuft der Zugang nach 7 Tagen ab.
   Google zeigt dann beim Login eine Warnung „nicht überprüft“ → *Erweitert* → *Weiter* (das ist deine eigene App).
2. **Anmeldedaten** → **OAuth-Client-ID** → Typ **Desktop-App** → JSON herunterladen,
   als `pipeline/client_secret.json` speichern (nicht ins Repo committen).
3. Auf deinem Laptop: `pip install google-auth-oauthlib` und `cd pipeline && python get_token.py`
   → Browser öffnet sich, mit dem Kanal-Konto anmelden.
4. Die drei angezeigten Werte als Secrets: **`YT_CLIENT_ID`**, **`YT_CLIENT_SECRET`**, **`YT_REFRESH_TOKEN`**.
5. **Kein Audit nötig** (Stand Dez. 2026, Antwort des YouTube-API-Teams): Uploads aus ungeprüften Projekten werden
   nicht mehr auf privat gesperrt, und `videos.insert` kostet 1 Einheit aus einem eigenen Topf von 100 Uploads/Tag.
   Testen ohne Veröffentlichung: Workflow **YouTube test upload** (`yt-test.yml`) lädt eine fertige Folge privat hoch.

## 4. Instagram und Facebook (Meta)

Instagram geht über die Facebook-Seite, darum beides zusammen. Ein Schlüssel reicht für beide.

1. **Facebook-Seite** „Brickhollow“ anlegen (facebook.com → Seiten → Neue Seite).
2. **Instagram**-Konto „brickhollow“ anlegen → Einstellungen → *Kontotyp und Tools* →
   **Zu professionellem Konto wechseln** → *Business* (oder Creator).
   Dann in Instagram oder in der Meta Business Suite **mit der Facebook-Seite verknüpfen**.
3. **developers.facebook.com** → *Meine Apps* → **App erstellen** → Anwendungsfall
   „Andere“ → Typ **Business**. Produkte hinzufügen: **Instagram** (API-Einrichtung mit Facebook Login)
   und **Facebook Login for Business**.
   **Wichtig:** Beiträge aus einer App im Entwicklungsmodus sieht nur, wer eine Rolle in der App hat.
   Darum die App auf **Live** schalten: *App-Einstellungen → Allgemein* Datenschutz-URL
   (`…github.io/YT-Shorts/privacy.html`), AGB-URL (`terms.html`), Datenlöschung (`privacy.html`), Kategorie und
   Icon eintragen, speichern, dann oben den Schalter **Live** / *App veröffentlichen*. Für deine eigene Seite reicht
   Standard-Zugriff, ein App Review ist nicht nötig.
4. **Graph API Explorer** (developers.facebook.com/tools/explorer): deine App wählen →
   *User Token* → Berechtigungen anhaken: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`,
   `instagram_basic`, `instagram_content_publish`, `business_management` → **Generate Access Token**.
5. Token ohne Python (nur Browser): Im **Access Token Debugger** (developers.facebook.com/tools/debug/accesstoken)
   den Token prüfen → **Extend Access Token** → den langen Token kopieren. Zurück im Graph API Explorer diesen
   Token einsetzen und `me/accounts?fields=name,access_token,instagram_business_account` abfragen.
   (Alternative mit Python: `python tools/meta_token.py`.)
6. Die drei Werte als Secrets: **`META_PAGE_TOKEN`** (access_token der Seite), **`FB_PAGE_ID`** (id der Seite),
   **`IG_USER_ID`** (instagram_business_account.id).
   Der Seiten-Token läuft nicht ab (ausser du änderst dein Facebook-Passwort).
7. Test: Actions → **Meta test** → *mode = check* (postet nichts). Danach *mode = post* für einen echten Testpost
   (öffentlich, Facebook-Seiten-Reels und Instagram haben keinen privaten Modus).

## 5. TikTok

Bis TikTok die App geprüft hat, schickt die Pipeline jedes Video als **Entwurf in deine TikTok-Inbox**
(Variable `TIKTOK_MODE`, Standard `inbox`). Du öffnest die Benachrichtigung in der App, fügst den Text ein und
tippst auf *Posten* – öffentlich, dein Konto bleibt öffentlich. Nach der Prüfung postet sie direkt (Schritt 7).

1. **GitHub Pages einschalten** (für Datenschutz-Seite und Login): Repo → *Settings* → *Pages* →
   *Deploy from a branch* → `main` / `/docs` → Save. Nach 1–2 Min. ist
   `https://jeremy-ruiz.github.io/YT-Shorts/` online (genaue Adresse steht dort).
2. **developers.tiktok.com** → mit deinem TikTok-Konto anmelden → *Manage apps* → **Connect an app**.
   - Terms of Service URL: `https://jeremy-ruiz.github.io/YT-Shorts/terms.html`
   - Privacy Policy URL: `https://jeremy-ruiz.github.io/YT-Shorts/privacy.html`
   - Plattform: **Web**, Website: `https://jeremy-ruiz.github.io/YT-Shorts/`
   - Produkte: **Login Kit** und **Content Posting API** (mit *Direct Post* eingeschaltet).
   - Scopes: `user.info.basic`, `video.upload`, `video.publish`.
   - Login Kit → Redirect URI: `https://jeremy-ruiz.github.io/YT-Shorts/tiktok-callback.html`
3. App zur Prüfung einreichen (*Submit for review*). Das Demo-Video kann ein Bildschirm-Video sein, wie
   die Pipeline ein Video hochlädt.
4. Schon vor der Prüfung: unter *Sandbox* dein TikTok-Konto als Testkonto eintragen.
   Auf deinem Laptop oder im Browser in einem Codespace (Repo → *Code* → *Codespaces* → *Create*):
   `pip install requests && python tools/tiktok_token.py` → Client Key und Secret eingeben, den Link
   öffnen, anmelden, den angezeigten Code zurück ins Terminal kopieren. Codespace danach löschen.
5. Secrets: **`TIKTOK_CLIENT_KEY`**, **`TIKTOK_CLIENT_SECRET`**, **`TIKTOK_REFRESH_TOKEN`** (365 Tage gültig).
6. Test: *Actions* → **TikTok test upload** → *Run workflow*. Das Video kommt als Entwurf in deine Inbox.
7. Nach bestandener Prüfung: Repository-Variablen **`TIKTOK_MODE`** = `direct` und
   **`TIKTOK_PRIVACY`** = `PUBLIC_TO_EVERYONE`.

Optional: TikTok gibt manchmal einen neuen Refresh-Token aus. Damit die Pipeline ihn selbst speichert,
einen *Fine-grained personal access token* mit Recht „Secrets: Read and write“ für dieses Repo als
Secret **`GH_ADMIN_TOKEN`** hinterlegen. Ohne ihn erscheint im Log eine Warnung, dann Schritt 4 wiederholen.

## 6. Snapchat

Snapchat hat keine offene Schnittstelle für Spotlight. Nach jeder Veröffentlichung steht im Freigabe-Issue
ein Download-Link; das Video in der Snapchat-App unter **Spotlight** posten (ca. 1 Minute).

---

## So läuft es danach jeden Tag

1. **17:07** sammelt GitHub die Zahlen der erfolgreichsten Roblox-Story-Shorts der letzten 7 Tage.
2. **~18:47** wertet Claude sie aus (Trend-Scout), schreibt daraus **drei verschiedene Folgen** (Story-Writer)
   und setzt Musik, Effekte und Stimmung (Sound-Designer).
3. **Über Nacht** rendert GitHub die drei Videos nacheinander (je ca. 30 Min.). Jedes fertige Video kommt als
   Kommentar ins Issue **„Auswahl TT.MM.: 3 Folgen“** (Benachrichtigung per Mail oder GitHub-App).
4. **Am Morgen** schaust du sie an und antwortest im Issue:
   - `/ok 2` → Option 2 wird sofort auf allen eingerichteten Plattformen gepostet, die Links kommen als
     Kommentar, für Snapchat ein Download-Link. Die anderen zwei kommen ins **Archiv**.
   - `/nochmal 2 mach den Twist überraschender` → Option 2 wird neu geschrieben (beim nächsten
     Claude-Durchlauf, spätestens nach 3 Std.) und neu gerendert.
   - `/stop` → nichts posten, alle fertigen Videos kommen ins Archiv.
5. **Archiv:** Das Issue „📦 Archiv“ listet alle fertigen, nicht geposteten Folgen mit Video-Link.
   Dort `/post ep05` kommentieren, um eine davon später zu posten.

Solange eine Auswahl auf deine Entscheidung wartet, schreibt die Pipeline keine neuen Folgen.
Pausieren: Repository-Variable **`AUTOPILOT_PAUSED`** = `true`.
Optional: **`APPROVER`** = dein GitHub-Name (dann wirst du dem Issue zugewiesen und bekommst sicher eine
Benachrichtigung), **`APPROVERS`** = weitere GitHub-Namen, die freigeben dürfen (Komma-getrennt),
**`PLATFORMS`** = z. B. `youtube,tiktok`, um nur auf bestimmte Plattformen zu posten.

Warum die Freigabe bleibt: YouTube zahlt seit Juli 2025 nichts für „inauthentische“ Massenware ohne
menschliche Mitarbeit. Deine tägliche Auswahl und deine Änderungswünsche sind genau diese Mitarbeit.
