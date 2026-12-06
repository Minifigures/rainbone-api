# Rainbone API

The FastAPI backend behind [rainbone.health](https://rainbone.health), built at Hack the Valley 11 by
Galit Tauber, Camila Rojas, Jisara Wuttikreekiat and Marco Anthony Ayuste.
Source: [galitau/Rainbone_prod_hackthevalley11](https://github.com/galitau/Rainbone_prod_hackthevalley11).

This repository hosts the backend on a free Render web service, replacing the original Vultr Compute
instance and Object Storage bucket so the project can stay online at no cost.

- `Dockerfile` builds the backend unchanged from a pinned commit of the source repository.
- `rainbone_space.py` starts an in-process S3 emulator (moto) seeded from `seed.tar.gz`, a copy of the
  old bucket's CTPelvic1K bone meshes and lesion-progression frames (sha256-checked against the
  bucket's manifest when copied), then serves the app on `$PORT`.
- `render.yaml` describes the free web service. The site at rainbone.health forwards `/api/*` and
  `/health` here through the frontend's `API_PROXY_TARGET` setting.

Optional environment variables: `GEMINI_API_KEY` and `GROQ_API_KEY` for live AI answers (without them
the explanations use the offline template), and `DATABASE_URL` for simulation history. The clinical
facts come from the bundled copies in the source repository.

The free instance sleeps after 15 minutes without traffic, so the first request after a pause takes
about a minute while it wakes up.

Research prototype, not a medical device.
