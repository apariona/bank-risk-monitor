# Publish the app

These steps put the code on GitHub and the app on Streamlit Community Cloud, which is free for public apps.

## Before you start

- You need a GitHub account and a [Streamlit Community Cloud](https://share.streamlit.io) account.
- This project has its own git repository in the `bank-risk-monitor` folder. Run the commands from there, not from the folder above it.
- Commits use a GitHub no-reply address. Check it before you push:

```powershell
git log -1 --format="%an <%ae>"
```

## 1. Check that everything passes

```powershell
.\.venv\Scripts\python.exe -m pytest
```

```powershell
git status
```

`git status` should say there is nothing to commit.

## 2. Create an empty GitHub repository

1. Go to https://github.com/new.
2. Name it `bank-risk-monitor` and choose **Public**.
3. Leave "Add a README", ".gitignore" and "license" off.
4. Select **Create repository**.

## 3. Push

Replace `YOUR-USERNAME`:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/bank-risk-monitor.git
```

```powershell
git push -u origin main
```

A sign-in window opens the first time. Then open the **Actions** tab on GitHub and check that the `tests` workflow passes.

## 4. Deploy

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Select **Create app**, then deploy a public app from GitHub.
3. Fill in:
   - **Repository:** `YOUR-USERNAME/bank-risk-monitor`
   - **Branch:** `main`
   - **Main file path:** `app/app.py`
4. Open **Advanced settings** and choose **Python 3.12**. Do not skip this: on 3.14 the build hangs, because pandas 2.2.3 has no ready-made install for it. No secrets are needed.
5. Select **Deploy**. The first build takes a few minutes.

## 5. Check the live app

- Search `24735`. You should see Silicon Valley Bank, marked as failed.
- Open Compare, Industry, Backtest and Methodology.
- Open it on your phone.
- Paste the app's address into `app:` under `links:` in `config.yaml`, then run `.\.venv\Scripts\python.exe run.py report`, commit and push. This adds the link to the README and to the results page.

## 6. Turn on the results page

`docs/index.html` is a quick-loading summary that GitHub hosts for free. Unlike the app, it never sleeps.

1. On GitHub, open the repository's **Settings**, then **Pages**.
2. Under **Source**, choose **Deploy from a branch**.
3. Choose the branch `main` and the folder `/docs`, then select **Save**.
4. After a minute or two it opens at https://YOUR-USERNAME.github.io/bank-risk-monitor/.
5. Put that address in the **Website** box, behind the gear next to **About** on the repository's main page.

## Updating the data

New quarters appear about two months after quarter-end.

```powershell
.\.venv\Scripts\python.exe run.py refresh
```

```powershell
.\.venv\Scripts\python.exe run.py backtest
```

```powershell
git add -A; git commit -m "Refresh FDIC data"; git push
```

Streamlit redeploys after each push. A refresh can change the backtest numbers slightly, because banks amend reports and new failures are added. Read the updated README before pushing, since its wording was written for the current results. Each refresh also adds about 23 MB to the repository, so once a quarter is enough.

## If something goes wrong

| Problem | Fix |
|---|---|
| Build fails while installing packages | Check that Python 3.12 is selected in Advanced settings |
| "File not found" for `data/app/...` | Run `run.py build`, then commit the `data/app` folder |
| The app is asleep | Free apps sleep when unused. Open the link and wake it |
