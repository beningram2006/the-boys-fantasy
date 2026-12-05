# The Boys Next-Gen Fantasy Atlas — automatic ESPN updates

Public website for ESPN league **96353309**. Includes the 2020–2026 history and forecasting dashboard.

## One-time setup

1. In your GitHub repository `beningram2006/the-boys-fantasy`, click **Add file → Upload files**. Upload `index.html`, `refresh.py`, `README.md`, and the workflow at `.github/workflows/espn-refresh.yml`. To preserve nested directories, upload the files/folder using GitHub's browser drag-and-drop or use the GitHub web editor to create the workflow file with the correct path.
2. Under **Settings → Actions → General → Workflow permissions**, select **Read and write permissions** (if configurable), and save.
3. Under **Settings → Pages**, select **GitHub Actions** as the build and deployment source.
4. Visit **Actions → ESPN auto-refresh + website deploy → Run workflow**.
5. Once the deployment succeeds, open **https://beningram2006.github.io/the-boys-fantasy/**.

## Notes

- The workflow retrieves ESPN's **public league API** every hour and redeploys the site. Scheduled GitHub Actions can be delayed and need a repository activity history; use **Run workflow** any time for a manual refresh.
- The first deployment cannot be considered live until workflow succeeds. ESPN can change its API or apply rate limits; failed refreshes preserve existing public pages instead of inventing data.
- Simulations are historical-score models, **not official ESPN projections**. Actual playoff seeding rules may have extra tiebreakers and live player projections are not included.
- Historical 2020–2025 data is embedded in index.html; 2026 data updates on each run. To retain longer-term Git history, commits accumulate; you can disable autosync after the season.
- Your original Atlas HTML embeds league member names and season details, so publishing it makes these visible to anyone with the link. The site is intended for a public league.
- The Atlas forecasting UI was originally designed for Week 9; weekly automatic updates are added, but the human-readable date references in a few detail panels may remain historical until the next UI revision. In particular, playoff logic uses a simulated 7-team bracket rather than a complete ESPN playoff state machine.