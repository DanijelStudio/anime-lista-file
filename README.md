# Anime lista file

Svakog dana crta račun sa trenutnom statistikom javnog MyAnimeList profila i čuva ga u tri slike:
`1-anime.gif`, `2-manga.png` i `3-instagram.png`.

- **Ručno pokretanje:** Actions → Dnevni racun → Run workflow
- **Izgled računa:** `racun.html`
- **Čitanje brojeva i pravljenje slika:** `racun.py`
- **Vreme pokretanja:** `.github/workflows/racun.yml`

Ako MAL ne odgovori ili se brojevi ne slažu, stare slike ostaju i GitHub šalje mejl o neuspelom pokretanju.
