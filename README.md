# litetv-config

Remote configuration for LiteTV. The format of each file is documented in the app repository,
in `docs/remote-config.md`.

## Top 10 rows

`top10.json` holds the films and series in LiteTV's "Top 10 this week" rows. The **Top 10**
workflow rebuilds it every Monday from TMDB's weekly trending. It keeps only titles that are
already released and have a poster.

To change the list, edit `overrides.json`. Saving it re-runs the workflow, and you can also run
it by hand from the Actions tab.

- `pin`: TMDB ids placed first, in the order given.
- `block`: TMDB ids never shown, for example a title with no working stream.

The ids are the numbers in the TMDB page address. For example, the id of
`themoviedb.org/movie/278-the-shawshank-redemption` is 278.

The workflow needs a repository secret called `TMDB_KEY`, holding a TMDB v3 API key or v4
read-access token.

If the file is more than 10 days old, missing, or has fewer than 5 titles, the app reads TMDB's
weekly trending directly instead.
