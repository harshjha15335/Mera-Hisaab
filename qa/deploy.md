# HTTPS deployment options (lane C, task C2, optional bonus)

Why: the microphone works only on `localhost` or HTTPS, so phone testing (B7, H10) needs an HTTPS address. A live link for judges is a bonus, not a requirement. Drop this task if it threatens P0.

Checked 29 Nov 2026 on each provider's own docs unless marked. A human creates any account and accepts the terms; the agent does not.

## Options for one Docker container
| Option | Free limits (official docs) | SQLite data | Account | Fit |
|---|---|---|---|---|
| **Cloudflare quick tunnel** (`cloudflared tunnel --url http://localhost:3000`) | Testing only; random `trycloudflare.com` name that changes every run; 200 concurrent requests; no uptime guarantee ([docs](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/)) | Kept: it is your laptop's container | None | **Best for phone testing tonight.** Not a judge link: dies when the laptop sleeps |
| **Koyeb** free instance | 1 per organisation; 512 MB RAM, 0.1 vCPU, 2 GB SSD; scales to zero after **1 hour** without traffic; no volumes; Frankfurt or Washington only ([docs](https://www.koyeb.com/docs/reference/instances)) | Lost on restart or scale to zero | Required; card: not stated in docs | Judge link. Short idle sleep risk is lower than Render |
| **Render** free web service | Spins down after **15 min** without traffic; spin-up "about one minute"; 750 free instance hours per workspace per month; may restart at any time; filesystem ephemeral, no persistent disk ([docs](https://render.com/docs/free)) | Lost on spin-down, restart or redeploy | Required; card: not stated in docs | Judge link. A judge may wait about a minute on first open |
| Hugging Face Spaces (Docker) | Docs say Spaces that run compute (Docker, Gradio) need a paid plan; free disk is not persistent ([docs](https://huggingface.co/docs/hub/spaces-overview)) | Lost | Required | **Not free for Docker now.** Skip |
| Google Cloud Run | Monthly free allowance of requests and vCPU-seconds ([pricing](https://cloud.google.com/run/pricing)) | Lost (no local disk) | Google Cloud billing account | Skip: billing setup takes time and risks charges |

All free hosted options lose the SQLite file when the container restarts or sleeps. For the demo that is acceptable: the app has Demo Mode seed data, and the deck must say "demo host, data resets". Real use would need a managed database (PLAN.md section 14).

## Recommendation
1. **Tonight, for phone tests:** a Cloudflare quick tunnel from a laptop running `docker compose up`. No account.
2. **For a judge link, only if P0 and P1 pass:** Koyeb first (1 hour idle before sleep), Render as the fallback. The image already reads `PORT`, so either works without code changes.
3. Whatever is used, check the link in an incognito window and on a phone before it goes in the submission, and keep it running through evaluation (PLAN.md section 15).

## Steps
### A. Cloudflare quick tunnel (phone testing)
1. Install `cloudflared` from Cloudflare's official download page (Windows: `winget install --id Cloudflare.cloudflared`).
2. `docker compose up --build` in the repo.
3. `cloudflared tunnel --url http://localhost:3000`. It prints an `https://<random>.trycloudflare.com` address.
4. Open that address in Chrome on the phone, allow the mic, run H10 and H11 from qa/results.md.
5. Ctrl+C stops it. Don't post the address publicly: anyone with it can use your laptop's app while it runs.

### B. Koyeb (judge link)
1. A human signs up at koyeb.com with GitHub and accepts the terms.
2. Create Service, then Web Service, then GitHub, then repo `harshjha15335/Mera-Hisaab`, branch `main`.
3. Builder: **Dockerfile**. Instance: **Free**. Region: Frankfurt or Washington.
4. Port: `3000`, protocol HTTP. Health check path: `/api/health`.
5. No environment variables are needed.
6. Deploy, open the `*.koyeb.app` address, check the main screen loads and the mic prompt appears.

### C. Render (fallback)
1. A human signs up at render.com with GitHub and accepts the terms.
2. New, then Web Service, then repo `harshjha15335/Mera-Hisaab`, branch `main`. Language: **Docker**. Instance type: **Free**.
3. Health check path: `/api/health`. No environment variables are needed: Render sets `PORT` and the image listens on it.
4. Deploy, open the `*.onrender.com` address. The first open after 15 idle minutes takes about a minute.

Not verified yet: none of these hosted deploys have been run, and neither free-tier page explicitly says Dockerfile builds are allowed on the free instance. Confirm it in the create screen; if it is not offered, use the other provider.
