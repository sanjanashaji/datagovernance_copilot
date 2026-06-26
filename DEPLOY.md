# Deploy to Vercel + Render via GitHub

Repository: [sanjanashaji/datagovernance_copilot](https://github.com/sanjanashaji/datagovernance_copilot)

## Architecture

| Service | Platform | Directory |
|---------|----------|-----------|
| Frontend (Next.js) | [Vercel](https://vercel.com) | `frontend/` |
| Backend (FastAPI) | [Render](https://render.com) | `backend/` |

Push to the `main` branch on GitHub to trigger deployments after both platforms are connected.

---

## 1. Push code to GitHub

```bash
git remote set-url origin https://github.com/sanjanashaji/datagovernance_copilot.git
git push -u origin main
```

---

## 2. Deploy backend on Render

1. Sign in at [Render Dashboard](https://dashboard.render.com/).
2. Click **New** → **Blueprint**.
3. Connect the GitHub repo `sanjanashaji/datagovernance_copilot`.
4. Render reads `render.yaml` and creates the **datagovernance-api** web service.
5. Set these environment variables when prompted (or in **Environment** later):

   | Variable | Value |
   |----------|-------|
   | `GROQ_API_KEY` | Your Groq API key (required for AI chat) |
   | `GEMINI_API_KEY` | Optional Gemini fallback |
   | `CORS_ORIGINS` | Your Vercel frontend URL (see step 3) |

6. After deploy, copy the Render service URL, e.g. `https://datagovernance-api.onrender.com`.

> **Note:** Free-tier Render spins down after inactivity; the first request may take ~30s to wake up.

---

## 3. Deploy frontend on Vercel

1. Sign in at [Vercel Dashboard](https://vercel.com/dashboard).
2. Click **Add New** → **Project**.
3. Import `sanjanashaji/datagovernance_copilot` from GitHub.
4. Configure the project:

   | Setting | Value |
   |---------|-------|
   | **Root Directory** | `frontend` |
   | **Framework Preset** | Next.js |

5. Add environment variable:

   | Variable | Value |
   |----------|-------|
   | `NEXT_PUBLIC_API_URL` | Your Render backend URL (no trailing slash), e.g. `https://datagovernance-api.onrender.com` |

6. Click **Deploy**.

7. Copy your Vercel URL (e.g. `https://datagovernance-copilot.vercel.app`).

---

## 4. Link frontend and backend

1. In **Render** → **datagovernance-api** → **Environment**, set:

   ```
   CORS_ORIGINS=https://your-app.vercel.app
   ```

   Use your exact Vercel production URL. Redeploy if needed.

2. In **Vercel** → **Settings** → **Environment Variables**, confirm `NEXT_PUBLIC_API_URL` points to Render.

3. Redeploy the Vercel project so the env var is baked into the build.

---

## 5. Verify

- Frontend: open your Vercel URL → Dashboard loads.
- Backend health: `https://<render-url>/api/v1/health`
- API docs: `https://<render-url>/docs`

---

## Optional: full stack with Docker locally

```powershell
docker compose up --build -d
```

See [README.md](./README.md) for local development.
