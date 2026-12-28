# Felsökning

| Symtom | Kontroll |
|---|---|
| Ingen release eller 404 | Använd enskilda användarprofiler från GitHub fram till första taggade utgåvan. |
| Profilen syns inte | Aktivera U1 och rätt diameter innan import. Kontrollera systembiblioteket och namnen i Dependencies.json. |
| NoPoopTower har ett äldre namn | 0.10 Standard har bytt namn till 0.10mm High Quality. Behåll originalets inherits. |
| En lokal ändring skyddas | Exportera den först och jämför värden. Spara under nytt namn i Orca om båda ska behållas. |
| Systemprofil ändrad eller RESERV | Gör en ny manuell export av hela Printer Config Bundle för varje aktuell diameter. Kontrollera att du sparat till rätt katalog. |
| Ny profil har okänd kompatibilitet | Kontrollera arv och kompatibla skrivare i Orca. Exportera ny systemvariant. Skriptet avbryter vid oklara villkor. |
| Inget händer vid dubbelklick | Kör i Terminal för feltext. Kontrollera Python, körbehörighet och nedladdningens ursprung. På Windows använder du PowerShell enligt lokala säkerhetsregler. |
| SHA-256 avviker | Avbryt. Hämta fil och kontrollsummor från samma utgåva. |
| Ingen PR efter push | Öppna jämförelselänken i terminalen och kontrollera GitHub CLI-inloggningen. |
