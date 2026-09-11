# veccache-cli

A tiny SQLite cache for text-to-vector responses. Keys are SHA-256 hashes of the input text, so repeated lookups skip the embedding call.

Store a vector, then read it back by the original text:

```sh
python veccache.py put 'hello world' '[0.12, -0.4, 0.8]' --db cache.db
python veccache.py get 'hello world' --db cache.db
```

`stats` reports entry and hit counts. Missing entries exit with status 1 and print `cache miss` to stderr.
