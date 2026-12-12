# Deploy CompareKart

The app is one Streamlit file, `app/dashboard.py`, plus the `src/` package. It needs no secrets, no external API and no database server. The first start builds `data/comparekart.sqlite` from the seeded generator.

## Before you deploy

1. Run the checks:

   ```bash
   python scripts/build_data.py
   python -m unittest discover -s tests
   streamlit run app/dashboard.py
   ```

2. Make sure `data/comparekart.sqlite` and `data/generated/` are not committed. They are in `.gitignore`. The app rebuilds them.
3. Keep `requirements.txt` at the repo root. The host reads it to install packages.

## Option 1: Streamlit Community Cloud (free, easiest)

Good for a portfolio link. Free tier, public app, sleeps after a period of no visits.

1. Create a GitHub repository and push this folder:

   ```bash
   git init
   git add .
   git commit -m "CompareKart dashboard"
   git branch -M main
   git remote add origin https://github.com/<your-user>/comparekart.git
   git push -u origin main
   ```

2. Open <https://share.streamlit.io> and sign in with GitHub.
3. Click **Create app** → **Deploy a public app from GitHub**.
4. Fill in:
   - Repository: `<your-user>/comparekart`
   - Branch: `main`
   - Main file path: `app/dashboard.py`
5. Click **Deploy**. The first build takes 2–3 minutes.

You get a URL like `https://comparekart.streamlit.app`. Rename the app in **Settings** to change the subdomain.

Notes:

- The app must be public, or you need a Streamlit account with access to the private repo.
- If the build fails, open **Manage app** → the log. The usual causes are a missing package in `requirements.txt` or a wrong main file path.
- `.streamlit/config.toml` already sets the theme and `headless = true`. Cloud ignores the port.

## Option 2: Render (paid after the free trial, always awake)

Use this if you need a URL that does not sleep.

1. Push the repo to GitHub, as above.
2. In Render, choose **New** → **Web Service** and connect the repo.
3. Set:
   - Environment: `Python 3`
   - Build command: `pip install -r requirements.txt && python scripts/build_data.py`
   - Start command: `streamlit run app/dashboard.py --server.port $PORT --server.address 0.0.0.0`
4. Deploy. Render gives you `https://<name>.onrender.com`.

## Option 3: Hugging Face Spaces (free)

1. Create a new Space and choose the **Streamlit** SDK.
2. Upload the project files. Put `app/dashboard.py`, `src/`, `sql/`, `scripts/` and `requirements.txt` at the Space root.
3. In the Space settings, set the app file to `app/dashboard.py`.
4. The Space builds on its own. The URL is `https://huggingface.co/spaces/<user>/<space>`.

## Option 4: Your own server

On any Linux box with Python 3.10+:

```bash
git clone <repo> comparekart && cd comparekart
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_data.py
streamlit run app/dashboard.py --server.port 8501 --server.address 127.0.0.1
```

Put Nginx or Caddy in front for HTTPS, and run Streamlit under systemd or `tmux` so it restarts.

## What to check after deploy

- The banner "All prices are simulated" shows at the top.
- Overview loads five metric cards and two charts.
- Product explorer, Basket & savings, Commute and Methodology pages open.
- The sidebar starts closed on a phone.

## Limits of a public deploy

- All prices are simulated. State that in the page and in the repo description.
- No user data is stored, so there is no privacy or login work.
- The SQLite file is built at start. If you later load real data, move to a managed database and a scheduled ingestion job.
