# Up Widget

A square macOS widget that shows your three most recent [Up Bank](https://up.com.au)
transactions on the desktop / Notification Center. Personal, single-user, no balance shown.

Built as a native SwiftUI macOS app plus a WidgetKit extension: the app holds your Up
Personal Access Token and fetches transactions; the widget displays them.

![systemSmall widget showing three recent transactions]

## What it does

- A `systemSmall` (square) widget with your 3 latest transactions, newest first.
- Each row: merchant, amount (money out neutral, money in green), relative time ("2h ago").
- Held (pending) transactions are dimmed and marked with a clock.
- A tiny host app to paste your token, see the connected account, and refresh on demand.

## Requirements

- macOS 14 (Sonoma) or later — required for desktop widgets.
- Xcode 16+.
- An Up account and a **Personal Access Token** (free, from the Up app: Account → API,
  or developer.up.com.au). It starts with `up:yeah:`.
- An Apple ID signed into Xcode (a free personal team is enough — this is not distributed
  through the App Store).

## Build & run

1. Open `UpWidget.xcodeproj` in Xcode.
2. Select the **UpWidget** project → both the **UpWidget** and **UpWidgetExtension**
   targets → **Signing & Capabilities** → set **Team** to your own Apple ID team.
   Automatic signing provisions the App Group and Keychain entitlements.
3. Run the **UpWidget** scheme (⌘R).
4. In the app, paste your Up token and click **Connect**. It validates the token, fetches
   your transactions, and saves them where the widget can read them.
5. Add the widget: right-click the desktop → **Edit Widgets** (or Notification Center →
   **Edit Widgets**), search **Up Widget**, drag the square one out.

> The project is signed with a specific Development Team ID in `project.pbxproj`. Replace it
> with your own in the Signing & Capabilities editor (or the build will fail to sign).

## How it works

```
 ┌── Host app (UpWidget) ────┐        ┌── Widget (UpWidgetExtension) ─┐
 │  paste token → Keychain   │        │  timeline provider:           │
 │  fetch Up → write feed.json│       │   read token (Keychain)        │
 │  reload widget timeline    │       │   fetch Up → write feed.json   │
 └────────────────────────────┘       │   render 3 rows                │
             │   shared App Group container (feed.json: txns + fetchedAt)
             └───────────────────────────────────────────────┘
```

- **Token** is stored only in the macOS **Keychain** (shared access group), never in
  UserDefaults, a plist, or the App Group file. It never leaves your machine except as the
  `Authorization: Bearer` header on direct HTTPS calls to `api.up.com.au`.
- **Transaction data** is cached as `feed.json` in the shared **App Group** container so the
  widget renders even when the app is closed. It holds only merchant, amount, time and status.
- Both targets compile the same files from `Shared/` (`UpAPI`, `Keychain`, `FeedCache`,
  `UpModels`).

## Refresh timing

WidgetKit refreshes on the **system's** schedule, not a fixed clock. The code requests a
refresh ~15 minutes out, but macOS honours that loosely and stretches it on battery / Low
Power Mode, within a daily refresh budget. It is **not real-time**.

For an immediate update: open the app (it fetches on launch) or click **Refresh now**.

## Up API

- `GET /util/ping` — validate the token.
- `GET /accounts` — find the `TRANSACTIONAL` account.
- `GET /accounts/{id}/transactions?page[size]=3` — the 3 most recent.

## Project layout

```
Shared/                     Code compiled into both targets
  UpModels.swift            Config, Transaction model, Up JSON shapes
  UpAPI.swift               Up Bank API client
  Keychain.swift            Token storage (Keychain)
  FeedCache.swift           App Group read/write
UpWidget/                   The host app (SwiftUI)
  UpWidgetApp.swift
  ContentView.swift         Settings window: connect, status, refresh
UpWidgetExtension/          The WidgetKit extension
  UpWidgetBundle.swift
  Provider.swift            Timeline provider (fetch + fallback to cache)
  UpTransactionsWidget.swift  systemSmall view + states
gen_pbxproj.py              Script that generated project.pbxproj (kept for reference)
PRD.md                      Product requirements
```

## Scope

Deliberately small. No balance, no multiple accounts, no history beyond the latest 3, no
notifications, no App Store build. See [PRD.md](PRD.md) for the full requirements and
non-goals.

## Security

- The Up token is in the Keychain only. **Do not** paste it into any file in this repo.
- All traffic is HTTPS to `api.up.com.au`. No analytics, no third parties. Nothing leaves
  the machine except the direct calls to Up.

## License

Personal project. Not affiliated with or endorsed by Up (Up Money Pty Ltd).
