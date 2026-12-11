# Scanner 3D

Web app per smartphone (in italiano) per acquisire oggetti in 3D. Tutto il sito è un solo file: **`index.html`**. Three.js viene caricato da CDN, quindi non serve installare nulla.

Il sito è pubblicato con GitHub Pages: ogni volta che `index.html` cambia sul ramo `main`, viene controllato e poi messo online in automatico.

## Come aggiornare il sito (dal browser)

1. Rinomina il file nuovo sul tuo computer o telefono in **`index.html`** (tutto minuscolo, senza spazi, senza "(1)" o "(2)").
2. Apri il repository su GitHub e premi **Add file → Upload files**.
3. Trascina il nuovo `index.html`. **Non cancellare prima quello vecchio**: GitHub lo sostituisce da solo perché ha lo stesso nome.
4. Scrivi in basso una breve descrizione (es. "Aggiunto export STL") e premi **Commit changes**.
5. Apri la scheda **Actions** e guarda l'ultima esecuzione di "Controlla e pubblica il sito":
   - ✅ **verde**: il sito è online aggiornato dopo circa un minuto.
   - ❌ **rossa**: il file aveva un problema e **non è stato pubblicato**. Online resta la versione precedente, che funziona. Apri l'esecuzione, poi "Controllo di index.html", e leggi le righe che iniziano con `ERRORE`: dicono cosa correggere.

## Cosa controlla in automatico

- che esista `index.html` nella cartella principale;
- che non ci siano copie con nomi sbagliati come `index (1).html` o `index .html`;
- che il file non sia vuoto o caricato a metà (deve iniziare con `<!DOCTYPE html>` e finire con `</html>`);
- che i tag `<script>` siano tutti chiusi, che l'importmap sia valida e che il codice JavaScript non abbia errori di sintassi (con il numero di riga dell'errore).

Il controllo non prova le funzioni dell'app sul telefono: dopo un aggiornamento apri comunque il sito e prova la modalità che hai cambiato.

## Errori da evitare

| Da non fare | Perché |
|---|---|
| Cancellare `index.html` e poi caricare quello nuovo | Tra i due passaggi il sito resta senza pagina |
| Caricare file chiamati `index (2).html`, `Index.html`, `index .html` | GitHub Pages cerca esattamente `index.html` |
| Caricare un file scaricato a metà | Il controllo lo blocca, ma è meglio riaprirlo prima nel browser |

## Provare il controllo sul computer (facoltativo)

Con Node.js installato, dalla cartella del repository:

```
node .github/scripts/controlla-sito.mjs .
```

## Impostazione necessaria (una volta sola)

In **Settings → Pages → Build and deployment → Source** scegli **GitHub Actions**. Senza questa impostazione GitHub pubblica il file così com'è, senza controllo.
