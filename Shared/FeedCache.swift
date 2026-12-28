import Foundation

/// Reads/writes the latest transactions to the shared App Group container, so the widget can
/// render even when the app is closed. Holds no secrets, just display data + a timestamp.
enum FeedCache {
    private static var fileURL: URL? {
        FileManager.default
            .containerURL(forSecurityApplicationGroupIdentifier: AppConfig.appGroup)?
            .appendingPathComponent("feed.json")
    }

    static func save(_ feed: CachedFeed) {
        guard let url = fileURL else { return }
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        if let data = try? encoder.encode(feed) {
            try? data.write(to: url, options: .atomic)
        }
    }

    static func load() -> CachedFeed? {
        guard let url = fileURL, let data = try? Data(contentsOf: url) else { return nil }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try? decoder.decode(CachedFeed.self, from: data)
    }
}
