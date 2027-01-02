# hej.luft / Innova HRDS+ für Home Assistant

[![Release](https://img.shields.io/github/v/release/mikopp/homeassistant-innova-hrds)](https://github.com/mikopp/homeassistant-innova-hrds/releases)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)
[![Lint](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/lint.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/lint.yaml)
[![hassfest](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hassfest.yaml)
[![HACS](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hacs.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hacs.yaml)
[![hacs_badge](https://img.shields.io/badge/HACS-Default-orange.svg)](https://github.com/hacs/integration)

<!-- ha-marketplace:exclude-start -->
[![Dieses Repository im Marketplace von Home Assistant öffnen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mikopp&repository=homeassistant-innova-hrds&category=integration)
<!-- ha-marketplace:exclude-end -->

**Deutsch** · [English](README.md) · [Was ist neu?](https://github.com/mikopp/homeassistant-innova-hrds/releases/latest) · [Alle Releases](https://github.com/mikopp/homeassistant-innova-hrds/releases) (EN)

Holen Sie Ihr Entfeuchtungs- und Kühlmodul [**hej.luft HRDS+ 30 / 50**](https://www.hejluft.at/hrds),
hergestellt von [**Innova**](https://www.innova.it/en/), vollständig in Home Assistant.
Das Modul sitzt in der Zuluftleitung einer zentralen Wohnraumlüftung (KWL)
und bietet Taupunktentfeuchtung mit Lüftung.

Mit dieser Integration können Sie sehen, was es tut, es steuern und automatisieren.
Alles läuft lokal über Modbus, ganz ohne Cloud.

<img src="doc/images/controls.png" width="420" alt="Steuerelemente des HRDS+ in Home Assistant: Klima, Entfeuchten, Integration, Saison und Ein/Aus">

Die Bildschirmfotos und die weiterführenden Seiten sind auf Englisch (EN).

## Was Sie davon haben

**Das ganze Gerät in Home Assistant.** Eine Klima-Entität zum Entfeuchten, Kühlen
und Heizen, Live-Messwerte zu Temperaturen, Kompressor, Lüfter, Wasserkreis und
Alarmen, dazu die Einstellungen des Geräts. Auf Wunsch sogar das Installateurmenü
mit rund 120 Parametern. [Alle Entitäten](doc/entity-reference.md) (EN)

**Volle Automatisierung.** Jeder Messwert kann eine Automation auslösen, und jedes
Steuerelement lässt sich darin verwenden. Entfeuchten Sie, wenn Ihre eigenen
Feuchtesensoren es melden, stimmen Sie das Gerät auf Lüftung, Wärmepumpe oder
Solarstrom ab, oder lassen Sie sich bei einem Alarm benachrichtigen. Das geht auch,
wenn das Gerät weder Display noch Raumfühler hat.
Die Lüfterdrehzahl bestimmt das Gerät selbst; ändern können Sie Minimum und Maximum.
[In Automationen verwenden](doc/using.md#in-automations) (EN) ·
[Lüfterdrehzahl](doc/fan-and-airflow.md#fan-speed) (EN)

**Leitplanken, die das Gerät schützen.**

* **Sie behalten die Kontrolle.** Nach der Installation kann Home Assistant das Gerät
  nicht starten. Es zeigt die Messwerte und kann Einstellungen ändern; was es sonst
  steuern darf, schalten Sie frei.
* **Riskante Anforderungen werden abgelehnt**, mit Begründung: zum Beispiel Heizen
  im Solekreis, wo das Gerät einfrieren kann. Ein optionaler
  [Solewächter](doc/water-and-brine.md#brine-temperature-guard) (EN) verhindert den
  Start, wenn die Sole zu kalt ist.
* **Installateurwerte folgen den Empfehlungen des Herstellers.** Die Leistung des
  Kompressors lässt sich nur in den Grenzen einstellen, die hej.luft empfiehlt.
  Werte, die man nicht ändern soll, sind nur lesbar, und zerstörerische Funktionen
  wie das Zurücksetzen auf Werkseinstellungen fehlen bewusst.
  [Installateur-Gerät](doc/entity-reference.md#hrds-installer) (EN)
* **Probleme werden erklärt.** Eine Einrichtungsprüfung und eine Prüfung des
  Wasserkreises sagen, was nicht stimmt und was zu tun ist.

## Was Sie brauchen

* Ein [hej.luft HRDS+](https://www.hejluft.at/hrds) mit Modbus-Steuerplatine
  ([getestete Geräte und Anlagen](doc/tested-setups.md), EN) oder
  [dasselbe Gerät einer anderen Marke](#dasselbe-gerät-unter-anderen-namen), etwa Vortice
  oder VMC Group.
* **Ein Modbus-Gateway, das Sie separat kaufen.** Das HRDS+ hat selbst keinen
  Netzwerkanschluss und kein Modbus TCP, nur eine serielle Schnittstelle (Modbus
  RTU über RS-485). Das Gateway verbindet sie mit Ihrem Netzwerk.
  [Wie das geht und was einzustellen ist](doc/setup.md#the-modbus-gateway) (EN)
* Home Assistant 2026.11 oder neuer.

Am Gerät müssen Sie vorher keine Einstellungen ändern. Sobald es mit dem Gateway
verbunden ist, geschieht die ganze Einrichtung in Home Assistant.

Display und Raumfühler sind nicht nötig. Ohne sie entscheidet Home Assistant,
wann das Gerät läuft.

## Einrichten

<!-- ha-marketplace:exclude-start -->
### 1. Installieren

[![Dieses Repository im Marketplace von Home Assistant öffnen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mikopp&repository=homeassistant-innova-hrds&category=integration)

Oder öffnen Sie in den **Einstellungen** den **Marketplace**, suchen Sie nach
**hej.luft HRDS+ Dehumidifier** und installieren Sie die Integration.
<!-- ha-marketplace:exclude-end -->

### 2. Integration hinzufügen

Das Formular öffnet sich nach der Installation. Sie können es auch mit dieser
Schaltfläche öffnen oder unter **Einstellungen → Geräte & Dienste → Integration hinzufügen**:

[![Home Assistant öffnen und die Einrichtung des HRDS+ starten.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=innova_hrds)

Tragen Sie die Adresse Ihres Gateways ein und wählen Sie die Gerätegröße (30 oder
50). Prüfen Sie dann noch zwei Felder:

* **Ein verdrahtetes CNU2-Display ist angeschlossen**: nur einschalten, wenn das
  stimmt.
* **Wasserregister angeschlossen an**: den *Solekreis* wählen, wenn das Gerät im Solekreis einer
  Erdwärmepumpe hängt.

Die übrigen Felder können bleiben, wie sie sind. Alles lässt sich später ändern.
[Alle Felder erklärt](doc/setup.md#fields-and-options) (EN)

Nach dem Verbinden sehen Sie Ihr Gerät mit seiner Firmware:

<img src="doc/images/device-info.png" width="420" alt="Geräteinfo: HRDS+ von hej.luft (Innova) mit Firmware-Version">

### 3. Einrichtung prüfen

Öffnen Sie das Gerät **HRDS+ setup** und sehen Sie sich [*Einrichtungsprüfung*](doc/entity-reference.md#setup-check) an. Dort
sollte **In Ordnung** stehen.

<img src="doc/images/setup-check.png" width="420" alt="Sensoren des Geräts HRDS+ setup, Setup check zeigt OK">

Steht dort etwas anderes? Klicken Sie darauf und öffnen Sie die Attribute:
`to_fix` sagt, was zu tun ist. Mehr Hilfe:
[Setup check needs attention](doc/troubleshooting.md#setup-check-needs-attention) (EN)

### 4. Festlegen, was Home Assistant steuern darf

Anfangs zeigt Home Assistant die Messwerte und kann Einstellungen ändern, aber nichts
starten. Schalten Sie auf demselben Gerät
**HRDS+ setup** ein, was Sie steuern möchten:

| Funktion | Einschalten |
|---|---|
| Gerät ein- und ausschalten | [*Ein/Aus über Modbus freigeben (PH02)*](doc/entity-reference.md#enable-on-off-via-modbus-ph02) |
| Entfeuchten | [*Entfeuchtung (DEU) über Modbus freigeben (PH28)*](doc/entity-reference.md#enable-dehumidify-deu-via-modbus-ph28) |
| Im Sommer kühlen, im Winter heizen | [*Integration (INT) über Modbus freigeben (PH27)*](doc/entity-reference.md#enable-integration-int-via-modbus-ph27) |

Schalten Sie danach [*Betriebsanforderungen erlauben*](doc/entity-reference.md#allow-operational-requests) ein. Das ist der
Sicherheitsschalter: Solange er aus ist, kann Home Assistant nichts starten.

<img src="doc/images/modbus-enables.png" width="420" alt="Gerät HRDS+ setup mit eingeschalteter Betriebsfreigabe und den drei Modbus-Freigaben">

[Was jeder Schalter genau tut](doc/setup.md#what-home-assistant-may-control) (EN)

### 5. Erster Betrieb

Stellen Sie die Klima-Entität auf dem Gerät **HRDS+** auf **Entfeuchten**.
[*Gerätestatus*](doc/entity-reference.md#unit-status) wechselt auf *Ein*, und das Gerät startet nacheinander Wasserkreis,
Lüfter und Kompressor. Im Winter geht das nur, wenn [*Winter-Entfeuchtung*](doc/entity-reference.md#winter-dehumidification) es
erlaubt; ab Werk ist sie deaktiviert.

Es tut sich nichts? Siehe
[The unit does not start](doc/troubleshooting.md#the-unit-does-not-start) (EN).

## Im Alltag

| Klima-Modus | Was er tut |
|---|---|
| **Entfeuchten** | Trocknet die Luft; sie verlässt das Gerät etwas unter Raumtemperatur, mit kalter Sole kälter |
| **Kühlen** | Trocknet und kühlt die Luft (Sommer) |
| **Heizen** | Erwärmt die Luft mit Wasser aus Ihrem Heizkreis (Winter, nie bei Sole). Home Assistant fordert es nur an, wenn Sie es erlauben |
| **Auto** | Das Gerät entscheidet selbst (nur mit Display oder Raumfühler) |
| **Standby** | Ein, wartet auf eine Anforderung |
| **Aus** | Aus |

Mit Display oder Raumfühler kann das Gerät im Winter auch **von selbst heizen**, selbst
wenn Sie es in Home Assistant nicht erlaubt haben:
[The unit heats on its own](doc/using.md#the-unit-heats-on-its-own) (EN)

Ohne Display stellen Sie mit [*Saison*](doc/entity-reference.md#season) Sommer oder Winter passend zur
Jahreszeit ein. Ohne Display oder Raumfühler läuft das Gerät, solange
**Entfeuchten** oder **Kühlen** aktiv ist. Lassen Sie es daher von einer Automation
oder einem Hygrostaten ein- und ausschalten.

## Mehr über die Integration

Diese Seiten sind auf Englisch.

| Ich möchte … | Seite |
|---|---|
| Betriebsarten, Heizen und Sollwerte verstehen | [Using the integration](doc/using.md) |
| wissen, was ein Feld oder Setup-Schalter tut | [Setup in detail](doc/setup.md) |
| ein Problem lösen oder melden | [Troubleshooting](doc/troubleshooting.md) |
| die Parameter des Geräts sichern und nach einem Firmware-Update wiederherstellen | [Parameter backup and restore](doc/parameter-backup.md) |
| das Gerät mit Sole betreiben oder vor kaltem Wasser schützen | [Water circuit and brine](doc/water-and-brine.md) |
| wissen, was sich am Lüfter ändern lässt, oder die Luftmenge ablesen | [Fan and airflow](doc/fan-and-airflow.md) |
| eine Entität nachschlagen | [Entity reference](doc/entity-reference.md) |
| sehen, welche Geräte und Anlagen funktionieren | [Tested units and installations](doc/tested-setups.md) |
| sehen, was sich geändert hat | [Changelog](CHANGELOG.md) |
| wissen, warum es so gebaut ist | [Design decisions](doc/adr/README.md) |

## Release 0.10.3

Entwickelt und getestet an einem **HRDS+ 30 mit Umluft**, ohne Display und ohne
Fühler, im Solekreis einer Erdwärmepumpe.

Auf echter Hardware noch nicht getestet: das HRDS+ 50, Geräte ohne Umluft, Geräte
mit Display oder Fühlern, Kühlen auf Anforderung und Heizen. Wenn Sie
so ein Gerät haben, hilft [Ihr Bericht](https://github.com/mikopp/homeassistant-innova-hrds/issues/new?template=hardware_report.yml) (EN)
sehr.

Version 1.0 folgt, wenn sich eine vollständige Automation zusammen mit der
Wohnraumlüftung bewährt hat, geplant für Sommer 2027
([offene Punkte](plans/todo.md), EN).

> [!WARNING]
> Nutzung auf eigene Gefahr. Manche Einstellungen greifen auf Installateurebene in
> das Gerät ein. Ändern Sie nur, was Sie verstehen.

## Probleme melden

Bitte [eröffnen Sie ein Issue](https://github.com/mikopp/homeassistant-innova-hrds/issues/new/choose)
und hängen Sie die Diagnose-Ausgabe an.
[So erstellen Sie sie](doc/troubleshooting.md#reporting-issues) (EN)

Bitte melden Sie sich auch, wenn sich Ihr **HRDS+ anders verhält** als hier
beschrieben, selbst wenn nichts defekt ist. Geräte können sich in Firmware und
Einstellungen unterscheiden.

## Wissen über das Gerät selbst

Die Seiten oben handeln von der Integration. Alles, was über das **HRDS+ selbst**
bekannt ist, steht gesammelt in [`doc/references/`](doc/references/README.md). Das hilft auch
ohne Home Assistant, etwa bei der Planung, im Gespräch mit dem Installateur oder
wenn Sie sich fragen, warum das Gerät etwas tut. Die Seiten sind auf Englisch, die
Handbücher von hej.luft auf Deutsch.

| Sie möchten wissen … | Seite |
|---|---|
| wie sich das Gerät verhält: Start und Stopp, Sommer und Winter, Lüfter, Kompressor, Wasser, Alarme, und was an einem echten Gerät getestet wurde | [Unit behaviour](doc/references/UNIT_BEHAVIOUR.md) |
| welche Luftmenge, Kühlleistung und Leistungsaufnahme es hat | [Technical data](doc/references/README.md#technical-data-airflow-capacity-power) |
| welche Parameterwerte hej.luft vorsieht und wie man sie nach einem Firmware-Update lädt | [Vendor parameters](doc/references/VENDOR_PARAMETERS.md) |
| was ein Modbus-Register wie [PH02_Enable_OnOffByBMS](doc/references/MODBUS_REGISTERS.md#ph02) bedeutet, auch nach seinem Parametercode | [Modbus registers](doc/references/MODBUS_REGISTERS.md) |
| was der Hersteller sagt: Handbücher, Hydraulikpläne und Modbus-Anleitung (PDF) | [Source documents](doc/references/README.md#source-documents) |

Die Handbücher sind © hej.luft / INNOVA S.r.l.

## Dasselbe Gerät unter anderen Namen

[**Innova**](https://www.innova.it/en/) (INNOVA S.r.l., Italien) stellt das Gerät her. Auch andere
Firmen verkaufen es, in gleicher oder leicht abweichender Form, etwa mit anderem
Kompressor oder Display:

| Marke | Produkt | Mit dieser Integration |
|---|---|---|
| **hej.luft** | [HRDS+ 30](https://www.hejluft.at/hrds) | **Getestet** |
| **hej.luft** | [HRDS+ 50](https://www.hejluft.at/hrds) | Noch nicht getestet, sollte aber funktionieren |
| **Vortice** | [HRDS 30 DC, 30 R DC, 50 DC, 50 R DC](https://www.vortice.it/it/vmc_recupero_calore/moduli-aggiuntivi-da-condotto/per-deumidificazione) | Noch nicht getestet |
| **VMC Group** | [MDR K, MDR K R](https://www.vmcgroup.it/prodotti-deumidificatori/mdr-k) | Noch nicht getestet |
| **Geatherm** | [GEA INDEU](https://www.geatherm.it/vmc-deumidificazione/deumidificatore-vmc/) (passt nach den Daten) | Noch nicht getestet |
| **Cappellotto** | vermutlich [Air Fresh I-S](https://www.cappellottosrl.com/prodotti/trattamento-aria/sistemi-di-ventilazione-residenziale/air-fresh-i-s/) | Noch nicht getestet |

Das **HRDS+ 50** sollte funktionieren, weil es sich vom HRDS+ 30 nur in der Größe und
wenigen Einstellungen unterscheidet. Bei den anderen Marken ist es offen: Die
Integration verbindet sich nur, wenn sie die Steuerung des Geräts erkennt, und ändert
nichts an einem Gerät, das sie nicht erkennt.
[Was über die einzelnen Geräte bekannt ist](doc/tested-setups.md#the-same-unit-under-other-names) (EN)

### Haben Sie eines davon? Bitte melden Sie sich!

Probieren Sie die Integration aus und **[senden Sie einen Hardware-Bericht](https://github.com/mikopp/homeassistant-innova-hrds/issues/new?template=hardware_report.yml)**
(EN), egal ob es funktioniert oder nicht. Das Formular fragt nach der Diagnose-Ausgabe
([so erstellen Sie sie](doc/troubleshooting.md#reporting-issues), EN). Jeder Bericht
hilft dem nächsten Besitzer desselben Geräts.

## Danke

* **Murphy08** von hej.luft für die geduldigen Antworten auf Fragen zum HRDS+ im
  [Forum energiesparhaus.at](https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636)
  und per E-Mail. Vieles, was dieses Projekt über das Gerät weiß, stammt daraus.
* **[hstrohmaier](https://github.com/hstrohmaier)**, dessen
  [`ha_comfoconnectpro`](https://github.com/hstrohmaier/ha_comfoconnectpro) als
  Grundgerüst für diese Integration gedient hat.
