# Inventering och verifiering

## Underlag 2026-12-28

- Ursprunglig main vid 91434a2 innehöll fyra buntar och Apache License 2.0. Historiken finns kvar. Inga 3MF-filer eller fristående G-code-filer påträffades.
- Senaste kompletta export före arbetet var Export 2026-12-28 14-10-59-045439. Sju arkiv gav 18 JSON-poster inklusive fyra manifest och sex unika profiler. [Tabellen](../README.md#profiler) genereras från JSON.
- Båda filamenten och båda processerna matchade sparade användarfiler och de ursprungliga GitHub-paketen. Katalogen för egna skrivare var tom. Systembiblioteket innehöll även 0,6 och 0,8 mm men de ingick inte i de valda exporterna.
- Skrivarprofilerna i GitHub hade version 2.3.4.4. Den lokala exporten har 2.3.9.0. Startkod, verktygsbyte och standardfilament ändrades för båda. För 0,4 mm ändrades dessutom munstyckstyp och standardprocess. Båda originalens printer_settings_id har samma värde, även på 0,2 mm. Identifieraren bevaras. Typ och namn särskiljer profilerna.
- Alla tre äldre namn i användarnas inherits matchar renamed_from i det installerade biblioteket. Dependencies.json visar nuvarande namn och arvskedjor. Egna PETG-profilen saknar förälder.

## Skrivarkällor

Orcas fullständiga export hade 132 fält per skrivare. Efter upplösning av systemarvet kunde 81 inställningsfält kontrolleras direkt, inklusive start-, slut- och verktygsbyteskod. Exporten har även metadata och programstandarder som saknas i den enskilda maskinfilen. Därför används fullständig export med kontroll av systemversion och fält. Vid avvikelse stoppas körningen. Efter uppgradering av själva programmet rekommenderas ny manuell export även om biblioteksnumret är oförändrat.

Reservprofilerna i v2 avkodades och jämfördes. De är identiska med den lokala exportens maskiner. Originalskriptet bevaras separat. Den privata reservmappen ingår inte i Git.

[Snapmaker Orcas kod](https://github.com/Snapmaker/OrcaSlicer) och [Snapmakers profilbibliotek](https://github.com/Snapmaker/snapmaker-profiles) har olika underlag för licensbedömning. Ingen uttrycklig rätt att återdistribuera de fullständiga separata systemprofilerna har verifierats. Git innehåller därför referenser och SHA-256 över sorterad JSON för dessa två maskiner. Lokala exporter innehåller kompletta filer. Offentligt bygge innehåller användarprofilerna. Systemberoenden installeras via Orca.

## Kontrollnivå

Den lokala jämförelsen av samtliga sju paket normaliserade JSON-formatering, genererade bundle_id och ordningen i manifestets fillistor. Samtliga profilvärden matchade. Arkiv, inbäddade reservkopior och G-code granskades. Automatisk sökning efter privata uppgifter är ett komplement till manuell diffgranskning.

Testsviten använder isolerade kataloger. Den simulerar en import genom att placera de förberedda filerna i en testkatalog. Den provar både källskript och genererade startfiler när respektive kommandotolk finns. En riktig GUI-import, fysisk utskrift och nedladdning från en publicerad release återstår. Import stöds i [Orcas importkod](https://github.com/Snapmaker/OrcaSlicer/blob/v2.4.3/src/libslic3r/PresetBundle.cpp#L934). Inga ändringar har gjorts i aktiva profiler, Home Assistant, Spoolman eller skrivaren.
