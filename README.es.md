# envvar-lint

CLI chica que te avisa cuando tu `.env.example` se desincronizó de las
variables que tu código realmente lee, o cuando `docker-compose.yml`
usa una variable que te olvidaste de documentar.

Se instala como paquete Python, corre sobre la raíz del proyecto, y
sale con exit code distinto de 0 cuando encuentra drift — perfecta para
meter en CI.

## Por qué

Siempre es el mismo cuento. Alguien agrega `os.getenv("STRIPE_WEBHOOK_SECRET")`
un viernes. `.env.example` no se actualiza. Tres semanas después un
compañero clona el repo, copia `.env.example` a `.env`, se come una
hora cazando un 500 en staging que en realidad era un secret faltante.

Esto son 350 líneas de Python que convierten esa hora en cero.

## Instalar

```bash
pip install envvar-lint
```

Python 3.9+.

## Uso

```bash
# Desde la raíz del proyecto.
envvar-lint

# O apuntando a otro directorio.
envvar-lint path/al/proyecto

# Salida JSON (CI, jq).
envvar-lint --format json

# Ignorar vars built-in del SO.
envvar-lint --ignore HOME --ignore PATH

# Más estricto: también falla si .env.example declara vars que nadie usa.
envvar-lint --fail-on-unused
```

Exit codes: `0` limpio, `1` drift, `2` error de configuración.

## Qué escanea

| Lenguaje       | Patrones detectados                                      |
|----------------|----------------------------------------------------------|
| Python         | `os.environ["X"]`, `os.environ.get("X")`, `os.getenv("X")` |
| JS / TS        | `process.env.X`, `process.env["X"]`, `import.meta.env.X`   |
| Go             | `os.Getenv("X")`, `os.LookupEnv("X")`                    |
| Ruby           | `ENV["X"]`, `ENV.fetch("X")`                             |
| Shell          | `$VAR`, `${VAR}`                                         |
| docker-compose | bloque `environment:` + `${VAR}` en cualquier lado       |

Excluye por default `node_modules/`, `venv/`, `.git/`, outputs de
build. Es regex línea por línea, no un parser completo — por eso es
rápida y fácil de extender.

## Salida de ejemplo

```text
$ envvar-lint
Missing from .env.example (referenced in code/compose):
  - STRIPE_WEBHOOK_SECRET  [src/billing.py:42, docker-compose.yml (api)]
  - SENTRY_DSN             [src/app.py:7]

Declared in .env.example but never referenced:
  - LEGACY_FEATURE_FLAG
```

## Limitaciones conocidas

- No es un parser real. Lenguajes no cubiertos (Java, Kotlin, Rust) no
  se escanean aún — PRs bienvenidos.
- Nombres dinámicos tipo `os.getenv(prefix + key)` son invisibles para
  grep. Usá `--ignore` o declaralos a mano.
- No "arregla" `.env.example` por vos. A propósito: los defaults y
  comentarios son decisión tuya.

## License

MIT © 2026 Santiago Arteta
