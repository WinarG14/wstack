# Production parity and branch graduation

Load this before a merge to production or `main`.

## 1. Prove two production states

A test in `dev` or `test` mode does not prove production. Make a production build and prove both:

- **Feature on:** a user can reach it through a real entry point. No compile-time `DEV` or `test` flag turns it off.
- **Feature off, server error or 404:** nothing of the feature shows. No hook fetches before an early return. An optional call does not redirect to login. Old options and old deep links still work.

Compare both fallback states (404, and `[]` or `null`) with the screen before the change. The fallback adds no choice and empties no menu.

## 2. Scan the full branch

Read `<base>..HEAD`, not only the last commit. Remove each bridge that the live server now replaces:

- compile-time feature gates
- mock or stub adapters
- hardcoded lists and defaults
- browser storage that stands in for server data
- comments such as "until BE"

Keep pure client preferences (panel width, theme) and dev-only loggers.

## 3. Runtime overrides

A translation service, a config service or a feature flag can replace a code default. Check each on test and on production before you say that a default changed.

## 4. Merge loss, preview parity, and role checks

- If the branch includes merges, run `python3 <skill_dir>/scripts/git_merge_loss_check.py --repo <repo> --base <ref>` before the PR or merge. Fix every `STOP` and record `kept`, `restored` or `intended` for each `READ`.
- Record local checks before push and preview or staging checks after deployment separately. Verify the exact served commit or build on every reload. A sticky preview cookie or stale cache can serve the wrong version. Rerun checks after new commits.
- Record the exact account role with every proof. Admin accounts can silently bypass permission gates. Never test Viewer or No-Access paths on a resource the test account owns.
- Restore temporary role switches in `finally` and confirm the original role with a fresh read. Expiry timers do not prove recovery.
- If fixtures are missing, write "not reached with this account or data". Use "unreachable in code" only after auditing all callers and roles.
