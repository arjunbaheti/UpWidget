import WidgetKit
import SwiftUI

struct FeedEntry: TimelineEntry {
    let date: Date
    let state: FeedState
}

enum FeedState {
    case needsSetup                       // no token yet
    case needsReauth                      // token present but invalid/expired
    case ready(CachedFeed)                // transactions to show
    case empty(String)                    // connected, no transactions
}

struct Provider: TimelineProvider {
    /// How far out to ask the system for the next refresh. The OS honours this loosely.
    private let refreshInterval: TimeInterval = 15 * 60

    func placeholder(in context: Context) -> FeedEntry {
        FeedEntry(date: Date(), state: .ready(Self.sampleFeed))
    }

    func getSnapshot(in context: Context, completion: @escaping (FeedEntry) -> Void) {
        if context.isPreview {
            completion(FeedEntry(date: Date(), state: .ready(Self.sampleFeed)))
            return
        }
        Task { completion(await buildEntry()) }
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<FeedEntry>) -> Void) {
        Task {
            let entry = await buildEntry()
            let next = Date().addingTimeInterval(refreshInterval)
            completion(Timeline(entries: [entry], policy: .after(next)))
        }
    }

    /// Fetch fresh data on each system reload. On failure, fall back to cached data so the widget
    /// shows the last known transactions instead of an error.
    private func buildEntry() async -> FeedEntry {
        guard let token = Keychain.readToken(), !token.isEmpty else {
            return FeedEntry(date: Date(), state: .needsSetup)
        }
        do {
            let feed = try await UpAPI.fetchFeed()
            FeedCache.save(feed)
            if feed.transactions.isEmpty {
                return FeedEntry(date: Date(), state: .empty(feed.accountName))
            }
            return FeedEntry(date: Date(), state: .ready(feed))
        } catch UpError.unauthorized {
            return FeedEntry(date: Date(), state: .needsReauth)
        } catch {
            // Network/other error: use cached data if we have it.
            if let cached = FeedCache.load(), !cached.transactions.isEmpty {
                return FeedEntry(date: Date(), state: .ready(cached))
            }
            return FeedEntry(date: Date(), state: .empty(""))
        }
    }

    static let sampleFeed = CachedFeed(
        transactions: [
            Transaction(id: "1", description: "Market Lane Coffee", amountValueInBaseUnits: -560, currencyCode: "AUD", createdAt: Date().addingTimeInterval(-3600), isHeld: false),
            Transaction(id: "2", description: "Salary", amountValueInBaseUnits: 240000, currencyCode: "AUD", createdAt: Date().addingTimeInterval(-7200), isHeld: false),
            Transaction(id: "3", description: "Readings Bookshop", amountValueInBaseUnits: -3295, currencyCode: "AUD", createdAt: Date().addingTimeInterval(-10800), isHeld: true),
        ],
        fetchedAt: Date(),
        accountName: "Spending"
    )
}
