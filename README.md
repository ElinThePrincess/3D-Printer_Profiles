# Snapmaker U1 · profiler för Snapmaker Orca

Två munstycksstorlekar, gemensamma filamentkostnader och sparade processer. Utgångspunkten är Snapmaker Orca **2.4.3** med Snapmakers profilbibliotek **02.03.09.00**.

[Alla utgåvor](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases) · [Installation](Documentation/Installation.md) · [Uppdatering](Documentation/Updating.md) · [Utskriftskontroll](Documentation/Printing.md) · [Felsökning](Documentation/Troubleshooting.md)

## Börja här

1. Starta Snapmaker Orca. Aktivera Snapmaker U1 för **0,2 och 0,4 mm** i skrivarvalet. Kontrollera vilket munstycke som faktiskt sitter i varje huvud.
2. Efter första publiceringen hämtar du [profilpaketet](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/U1-Profiles.zip) och [SHA256SUMS](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/SHA256SUMS). Kontrollera filen enligt [installationsguiden](Documentation/Installation.md).
3. Packa upp den yttre ZIP-filen. Importera **Filament Presets.zip** och **Process Presets.zip** i `Bundles` via **File → Import → Import Configs**. Avböj ersättning av egna profiler. Kontrollera valen i ett nytt projekt.
4. Före första release kan du importera enskilda JSON-filer från [Filament](Profiles/Snapmaker-U1/Filament) och [Process](Profiles/Snapmaker-U1/Process). Filerna i Printer är referenser till inbyggda skrivare och ska aldrig importeras.

### Guidad installation och uppdatering

Efter första release finns [Install.command](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/Install.command) för macOS och [Install.ps1](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/Install.ps1) för Windows. De kräver Python 3.9+ och curl. Välj kategorier eller tryck Enter för alla. Importera de föreslagna filerna i Orca.

Kör [Update.command](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/Update.command) eller [Update.ps1](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/Update.ps1) för nästa version. Skriptet jämför lokala profiler med tidigare förberedda filer. Vid behov importerar du `Backup-*.zip` från motsvarande datum i `~/Snapmaker-U1-Imports`. Läs [återställningsguiden](Documentation/Updating.md) innan du ersätter något.

## Profiler

<!-- profiles -->

**Profilversion 1.0.0**

| Typ | Profil | mm | Ärver från |
|---|---|---|---|
| Filament | Anycubic PETG White @Snapmaker U1 (0.4 nozzle) | 0.4 | Fristående |
| Filament | Snapmaker PLA SnapSpeed @U1 - SEK | 0.4 | Snapmaker PLA SnapSpeed @U1 |
| Printer | Snapmaker U1 (0.2 nozzle) | 0.2 | System |
| Printer | Snapmaker U1 (0.4 nozzle) | 0.4 | System |
| Process | 0.10 Standard @Snapmaker U1 (0.2 nozzle) - NoPoopTower | 0.2 | 0.10 Standard @Snapmaker U1 (0.2 nozzle) |
| Process | 0.20 Standard @Snapmaker U1 (0.4 nozzle) - 2026-05-18 | 0.4 | 0.20 Standard @Snapmaker U1 (0.4 nozzle) |

<!-- end -->

### Välj efter utskrift

- **0,2 mm** · NoPoopTower ärver 0.10mm High Quality via ett äldre namn och stänger av primningstornet. Granska verktygsbyten i förhandsvisningen. Välj ett kompatibelt systemfilament för 0,2 mm.
- **0,4 mm** · Processen från maj har 0,20 mm lager, två väggar, 5 % rutnätsfyllning och aktiverat primningstorn. Kontrollera hållfasthetskraven innan du väljer låg fyllning.
- **SnapSpeed PLA** · Den sparade ändringen anger kostnad 170. Temperatur och flöde ärvs från Snapmakers 0,4 mm-profil.
- **Anycubic PETG White** · Fristående profil med 240 °C första lagret, därefter 235 °C, flödesfaktor 0,96 och högst 12 mm³/s. Kontrollera rulle och byggplatta före utskrift.

## Vad innehåller paketen?

| Export | Användning |
|---|---|
| Printer Config Bundle | En skrivare med kompatibla processer och filament, lokalt för systemskrivare |
| Filament Bundle | Filamentfamilj i .orca_filament-format |
| Printer Presets | ZIP med skrivarprofiler, lokalt för systemskrivare |
| Filament Presets | ZIP med alla egna filament |
| Process Presets | ZIP med alla egna processer |

Välj antingen kategorifiler eller motsvarande buntar för att undvika dubbelimport. En saknad profil beror ofta på fel valt munstycke eller en saknad systemprofil. [Felsökning](Documentation/Troubleshooting.md) beskriver kontrollerna.

## För administratören

Spara ändringar i Orca och dubbelklicka på [Export-and-Update.command](Scripts/Update/Export-and-Update.command) i en lokal Git-klon efter att grundändringen har granskats och införts. [Arbetsflödet](Documentation/Updating.md) beskriver granskning, versionstaggar och när en ny manuell skrivarexport behövs.

Repositoryts befintliga [Apache-licens](LICENSE) är oförändrad. Snapmakers separata [profilbibliotek](https://github.com/Snapmaker/snapmaker-profiles) har ingen tydlig licens för vidarepublicering. Därför distribueras systemskrivarna via Orca. [Inventering och verifiering](Documentation/Verification.md) beskriver avgränsningen.
