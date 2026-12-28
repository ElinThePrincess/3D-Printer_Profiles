# Installation

Aktivera U1 med rätt munstycken i Snapmaker Orca och spara öppna ändringar. Skripten använder den lokala standardprofilen. Om du använder ett separat konto eller en annan datamapp ska du först kontrollera var dina profiler finns. Gör en egen export via Orca innan manuell import.

## Kontrollera filerna

Hämta [senaste utgåvan](https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest) och SHA256SUMS från samma utgåva. Om sidan är tom finns ännu ingen release. Öppna Terminal eller PowerShell i hämtmappen och jämför resultatet med raden för filen i SHA256SUMS. Avbryt vid avvikelse. Kontrollsumman upptäcker filfel men bevisar inte vem som publicerat filen.

På Mac kör du exempelvis

```sh
shasum -a 256 Install.command
chmod +x Install.command
./Install.command --dry-run --categories All
```

På Windows kör du

```powershell
Get-FileHash .\Install.ps1 -Algorithm SHA256
.\Install.ps1 --dry-run --categories All
```

## Guidad import

Använd Python 3.9 eller senare och curl. Dubbelklicka på Install.command på Mac eller kör `.\Install.ps1` i PowerShell. Skriptet hämtar senaste publicerade paketet, verifierar SHA-256 och läser sparade JSON-filer i `user/default`. Ange exempelvis `Filament Process` eller tryck Enter för alla. Printer visar vilka systemskrivare du behöver aktivera. Inga systemfiler skrivs till Orca.

Granska rapporten. Välj **File → Import → Import Configs** i Orca och välj endast `Import-*.zip` i den nya datummappen. Om ett namn som du vill behålla redan finns, avböj ersättning. Välj sedan rätt skrivare, process och filament i ett nytt projekt. Om inga filer skapats för en kategori kan allt redan vara identiskt eller skyddat.

## Manuell import

Kontrollera `U1-Profiles.zip` med samma metod. Packa upp den en gång. Importera önskade ZIP-filer under Bundles eller enskilda profiler under Profiles. Lägg aldrig hela det yttre arkivet i Orca. References innehåller bara metadata. Använd programmets egen export som säkerhetskopia vid den här metoden.

## Alternativa mappar

- På macOS används `~/Library/Application Support/Snapmaker_Orca` och på Windows `%APPDATA%\Snapmaker_Orca`.
- Ange `--config` följt av sökvägen till mappen som innehåller user, `--out` för separat importhistorik och `--source` för en lokal mapp med U1-Profiles.zip och SHA256SUMS. Använd samma historik för samma installation.
- Programversionen läses ur appens Info.plist respektive Windows avinstallationsregister när den kan identifieras.
