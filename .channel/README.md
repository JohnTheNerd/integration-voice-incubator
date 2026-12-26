# Voice Incubator integration releases

This fork tracks the upstream integration's main branch. GitHub Actions runs **Publish Voice Incubator integration** daily at 09:41 UTC and on demand from main. Enable Actions on the fork and run it manually once to get the first release.

- Keep the publishing files on main. GitHub's Sync fork button can remove them if you discard commits.
- feat/assist-area-timers is managed. A clean upstream rebase updates this branch.
- pr/assist-area-timers stays independent for upstream review.
- combined is generated. The release tag points at its tested commit. An upstream base of 0.3.2 produces 0.3.2.1, then 0.3.2.2, and so on. A subsequent base of 0.3.3 starts at 0.3.3.1.

The first job has read access. It tests the rebased candidate with Home Assistant before the write job updates the two generated refs together with explicit leases. The release uses the tagged source tree and upstream hacs.json. An unchanged run also checks for an interrupted release. A merge conflict or failed test leaves the previous release in place. Review upstream changes to GitHub workflows manually if GitHub refuses to update them. If upstream adopts the fix, review switching back to upstream.

After a stable release appears on GitHub, add the fork as an integration in HA Marketplace. The existing integration domain is voice_incubator. Marketplace allows one repository per domain. Removing a configured integration can delete device and entity registrations. Plan any necessary migration first.

This workflow publishes releases only. Home Assistant checks for updates, the operator chooses when to install and restart Core. The app and ESPHome firmware have their own update cycles.
