# Före utskrift

1. Öppna filamentlagret i Spoolman, direkt eller via Home Assistant. Sök på tillverkare, produkt, material och färg. Bekräfta spolens ID mot etiketten. Kontrollera att spolen är tillgänglig och inte arkiverad.
2. Läs återstående vikt i gram. Skiva modellen och jämför förbrukningen per material med vikten på respektive spole. Räkna med primning, verktygsbyten och en marginal. Väg spolen och dra av tomspolens vikt om lageruppgiften är osäker.
3. Kontrollera huvud 1–4 på U1. Följ filamentet från varje fysisk spole till rätt huvud. Jämför med skrivarens display och eventuell visning i Home Assistant. En vald spole i Spoolman bevisar inte att den sitter i ett visst huvud.
4. Matcha huvud, material, färg och munstyckets faktiska diameter med Orcas tilldelning. Välj SnapSpeed endast för rätt PLA och Anycubic PETG White endast för motsvarande PETG. Båda egna profilerna hör till 0,4 mm. Vid 0,2 mm behövs ett annat kompatibelt filament.
5. Kontrollera byggplatta, temperaturer, primning och verktygsbyten i förhandsvisningen. Avbryt vid oklar märkning eller om vikt, material eller munstycken inte stämmer.

Skripten läser inga lageruppgifter och anropar varken Home Assistant, Spoolman eller skrivaren.
