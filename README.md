**I'm a senior software engineer with a team's output.** I work embedded in client teams: drop me into yours and I'll learn the stack and get things into production fast.

Agents have written all my code since January. In August 2026 I started building my own workflow and agent fleet around them, and I keep improving both. I run it from [T3 Code](https://github.com/pingdotgg/t3code) on my PC or my phone. I write the spec, agents build it in parallel, and nothing gets merged until it's tested, reviewed (up to three times) and green on CI. That's the jump you see below.

<picture><source media="(max-width: 600px)" srcset="assets/prs-phone.svg"><source media="(prefers-color-scheme: dark)" srcset="assets/prs-dark.svg"><img src="assets/prs-light.svg" alt="Merged PRs per week, Jun 1, 2026 to Jan 2, 2027. About 5 a week in the 9 weeks before Aug 3, 2026, when I started building my agent workflow, and about 69 a week over the last 4 full weeks, 14 times as many. Busiest week: 169 in the week of Nov 9, 2026. This week so far: 64 in 6 of 7 days. Since Aug 3, 2026: 1,018 PRs, median 248 lines. PR sizes: 37% under 100 lines, 38% 100–1k, 20% 1k–5k, 6% 5k+." width="820"></picture>

Since Aug 3, 2026: **1,018** PRs in **30+** repos. Tests make up **23%** of the lines I change. [Here's one that another team reviewed.](https://github.com/OpenZeppelin/openzeppelin-relayer/pull/892)

### My best work is private

[**951** of those 1,018 PRs](https://github.com/snnbotchway/snnbotchway/blob/main/stats/README.md) went to 25+ private projects for my employer and clients. All of it runs in production, and I can't link any of it. Think internal systems a business runs on every day, payment and messaging tools, and DeFi backends. Email me at [solomonbotchway7@gmail.com](mailto:solomonbotchway7@gmail.com) and I'll walk you through it, as far as my NDAs allow.

### What I can show

- [OptiFPL](https://optifpl.com): my Fantasy Premier League planner. It plans your transfers, captain and chips for the rest of the season and can make the moves for you. I also tested an AI agent against it on 200 real teams, and the agent lost, so it's not in the product.
- [faultline](https://github.com/snnbotchway/faultline): a better frontend for self-hosted GlitchTip. Issues, uptime, performance, logs, releases, alerts, the lot. I built it for the error tracking we run at work.
- [django-entra-staff](https://github.com/snnbotchway/django-entra-staff): staff sign-in for Django apps. Microsoft Entra, passwords that need an authenticator code, and access by group. Our internal apps at work sign in with it.
- [Scrimly](https://github.com/snnbotchway/scrimly-case-study): a tournament platform for mobile esports that I built on my own and ran in production. Teams uploaded their match screenshots and AI read the scores straight into the leaderboard.

### Merged upstream

- OpenZeppelin relayer: [Redis TLS support](https://github.com/OpenZeppelin/openzeppelin-relayer/pull/674) and [unique IDs for Redis workers](https://github.com/OpenZeppelin/openzeppelin-relayer/pull/892), plus [newer Node support](https://github.com/OpenZeppelin/openzeppelin-relayer-sdk/pull/168) in the SDK. I needed all three for client work in production, so I added them upstream.
- t3code: kept the preview browser on the latest Chrome security fixes ([156](https://github.com/pingdotgg/t3code/pull/27822), [157](https://github.com/pingdotgg/t3code/pull/30820)).
- djoser: [rewrote the activation email](https://github.com/sunscrapers/djoser/pull/731).

<details>
<summary>Lines shipped and PR sizes</summary>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/lines-dark.svg"><img src="assets/lines-light.svg" alt="Lines shipped per month, each PR counted up to 5,000 lines: 4k added and 3k deleted in May 2026; 7k added and 1k deleted in June; 11k added and 1k deleted in July; 13k added and 4k deleted in August; 36k added and 22k deleted in September; 99k added and 37k deleted in October; 278k added and 78k deleted in November; 244k added and 109k deleted in December" width="560"></picture>

Measure | Since Aug 3, 2026
--- | --:
[Lines shipped](https://github.com/snnbotchway/snnbotchway/blob/main/stats/README.md#lines-shipped), uncapped | 1.5M
PRs of 1,000 lines or more | 260
PRs of 5,000 lines or more | 58

</details>

Want to work together? Email me at [solomonbotchway7@gmail.com](mailto:solomonbotchway7@gmail.com).

<sub>Updated 2 Jan 2027 · <a href="https://github.com/snnbotchway/snnbotchway/blob/main/stats/README.md">How these numbers are counted</a></sub>
