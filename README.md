# The Boys Next-Gen Fantasy Atlas — automatic ESPN updates

Public website for ESPN league **96353309**. Includes the 2020–2026 history and forecasting dashboard.

## One-time setup

1. In your GitHub repository `beningram2006/the-boys-fantasy`, the website, refresh script, and GitHub Actions workflow have already been uploaded.
2. Under **Settings → Actions → General**, ensure GitHub Actions workflows are enabled. The workflow does not need repository write permissions.
3. Under **Settings → Pages**, select **GitHub Actions** as the build and deployment source.
4. Visit **Actions → ESPN auto-refresh + website deploy → Run workflow**.
5. Once the deployment succeeds, open **https://beningram2006.github.io/the-boys-fantasy/**.

## Notes

- The workflow retrieves ESPN's **public league API** every hour and redeploys the site. Scheduled GitHub Actions can be delayed and need a repository activity history; use **Run workflow** any time for a manual refresh.
- The first deployment cannot be considered live until workflow succeeds. ESPN can change its API or apply rate limits; failed refreshes preserve existing public pages instead of inventing data.
- Simulations are historical-score models, **not official ESPN projections**. Actual playoff seeding rules may have extra tiebreakers and live player projections are not included.
- Historical 2020–2025 data is embedded in index.html; 2026 data updates on each run. The live website is rebuilt and deployed directly each time. The original baseline remains in the repository.
- Your original Atlas HTML embeds league member names and season details, so publishing it makes these visible to anyone with the link. The site is intended for a public league.
- The Atlas forecasting UI was originally designed for Week 9; weekly automatic updates are added, but the human-readable date references in a few detail panels may remain historical until the next UI revision. In particular, playoff logic uses a simulated 7-team bracket rather than a complete ESPN playoff state machine.