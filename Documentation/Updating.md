# Uppdatering och återställning

## För användare

Kontrollera Update.command eller Update.ps1 mot SHA256SUMS enligt [installationsguiden](Installation.md). Kör först med `--dry-run --categories All`. Kör därefter utan dessa argument och välj kategorier. Uppdateringen hämtar senaste utgåvan och visar vad som ändrats. Importera de nya Import-filerna i Orca.

Historiken i `~/Snapmaker-U1-Imports` visar vad som förbereddes. En profil räknas som verifierad först när dess sparade JSON överensstämmer med föregående underlag. Orca kan normalisera en profil vid import. Vid avvikelse skyddas den. Jämför manuellt och spara egna ändringar under nytt namn. Kör Install igen om du hoppade över en import. Utgångna profiler lämnas kvar. Nya profiler kan väljas utan att befintliga namn skrivs över.

## Återställ tidigare värden

Öppna datummappen för den aktuella uppdateringen. Säkerhetskopior görs av profiler som är på väg att ersättas. Exportera eventuella nyare ändringar innan återställning. Importera `Backup-Process.zip` eller motsvarande direkt i Orca. Alternativt anger du datummappen efter `--restore` för att kontrollera och förbereda Restore-filer.

```sh
./Update.command --restore "$HOME/Snapmaker-U1-Imports/DATUMMAPP"
```

```powershell
.\Update.ps1 --restore "$HOME\Snapmaker-U1-Imports\DATUMMAPP"
```

Ersätt DATUMMAPP med rätt mappnamn. Kontrollera inställningarna efter import. Nya profiler som saknade föregångare tas bort manuellt i Orca vid behov. För full återgång finns [äldre utgåvor](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases). Återställda profiler skyddas som lokala ändringar.

## För administratören

1. Använd en aktuell klon av main med Git, Python 3.9+ och behörighet att pusha. Installera och logga in med GitHub CLI (`gh auth login`) för automatisk PR. Utan gh öppnas jämförelsen för sista bekräftelsen i webbläsaren.
2. Spara profilerna i Orca. Egna inställningar läses från `user/default/{machine,filament,process}`, även undermappar. För en ny systemvariant eller uppdaterat systembibliotek exporterar du först fullständiga Printer Config Bundles i Orca till `~/Mac Documents/3D-Print Profiles/Printer Config Bundle`. Behåll originalnamnen. När mappen innehåller U1-paket styr den hela urvalet. Exportera därför alla önskade varianter tillsammans. Använd inte förkortade maskinfiler från systemkatalogen.
3. Dubbelklicka på `Scripts/Export/Exportera-Snapmaker-v3.command` för enbart lokal export eller `Scripts/Update/Export-and-Update.command` för GitHub. Båda skriver en ny datummapp. Saknas en manuell bunt används senaste tillgängliga daterade export för samma skrivare, därefter en privat kopia i `.local/reserve` om sådan finns. RESERV visas tydligt. Nya kloner behöver en första manuell export. Kontrollera att gamla systemvarianter som hittas i historiken fortfarande ska vara med.
4. Administratörsskriptet jämför med origin/main i en tillfällig Git-arbetskopia. Ingen ändring ger ingen version. Ändringar föreslår patch, tillägg minor och borttagningar major. Kontrollera diffen, särskilt G-code, namn och borttagningar. Skriv **JA** för commit och push till separat branch. Inget slås ihop automatiskt.
5. Granska PR och tester. Efter godkänd merge kan du själv publicera från uppdaterad main med följande kommandon. En push av versionstaggen startar publiceringen.

```sh
git switch main
git pull --ff-only
git tag -a "v$(cat VERSION)" -m "Snapmaker U1 $(cat VERSION)"
git push origin "v$(cat VERSION)"
```

Bygg lokalt med `python3 Scripts/build.py` till en tom dist-mapp. Kör `python3 Scripts/security.py dist` och `python3 -m unittest discover -s tests`. Ändra profiltabellen via `python3 Scripts/build.py --docs`. Redigera aldrig genererade paket för hand.
