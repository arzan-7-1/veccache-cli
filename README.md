# veccache-cli

A tiny SQLite cache for text-to-vector responses. Keys are SHA-256 hashes of the input text.

```sh
python veccache.py get 'hello world' --db cache.db
```
