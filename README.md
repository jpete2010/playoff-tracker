# Fantasy playoff race tracker
A GitHub Actions workflow pulls the league from ESPN every 5 minutes during game windows and publishes the page with GitHub Pages. The page itself re-checks for new data every minute.

The ESPN login cookie lives only in the repository secret `ESPN_COOKIE` (`espn_s2=...; SWID={...}`), never in the code.
