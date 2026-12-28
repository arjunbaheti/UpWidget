import Foundation

// MARK: - Shared constants

enum AppConfig {
    /// Must match the App Group capability added to BOTH targets.
    static let appGroup = "group.net.arjunbaheti.UpWidget"
    /// Keychain access group / service for the Up token.
    static let keychainService = "net.arjunbaheti.UpWidget"
    static let keychainAccount = "up-personal-access-token"
    /// Widget kind identifier.
    static let widgetKind = "UpTransactionsWidget"
    /// Number of transactions shown.
    static let transactionCount = 3
}

// MARK: - A transaction as the widget needs it (decoded from Up, cached for display)

struct Transaction: Codable, Identifiable, Hashable {
    let id: String
    let description: String
    /// Signed amount in cents (negative = money out, positive = money in).
    let amountValueInBaseUnits: Int
    let currencyCode: String
    let createdAt: Date
    let isHeld: Bool

    /// Dollars as a signed Double.
    var amount: Double { Double(amountValueInBaseUnits) / 100.0 }
    var isOutgoing: Bool { amountValueInBaseUnits < 0 }

    /// "+$40.00" / "-$12.50"
    var formattedAmount: String {
        let fmt = NumberFormatter()
        fmt.numberStyle = .currency
        fmt.currencyCode = currencyCode
        fmt.positivePrefix = "+" + (fmt.currencySymbol ?? "$")
        let s = fmt.string(from: NSNumber(value: amount)) ?? "\(amount)"
        return s
    }

    /// "2h ago", "just now"
    var relativeTime: String {
        let fmt = RelativeDateTimeFormatter()
        fmt.unitsStyle = .abbreviated
        return fmt.localizedString(for: createdAt, relativeTo: Date())
    }
}

// MARK: - What the app writes to the App Group for the widget to read

struct CachedFeed: Codable {
    var transactions: [Transaction]
    var fetchedAt: Date
    var accountName: String
}

// MARK: - Up API JSON shapes (only the fields we use)

struct UpTransactionsResponse: Decodable {
    let data: [UpTransaction]
}

struct UpTransaction: Decodable {
    let id: String
    let attributes: Attributes

    struct Attributes: Decodable {
        let status: String          // "HELD" | "SETTLED"
        let description: String
        let createdAt: Date
        let amount: Amount
    }

    struct Amount: Decodable {
        let currencyCode: String
        let valueInBaseUnits: Int
    }

    func toTransaction() -> Transaction {
        Transaction(
            id: id,
            description: attributes.description,
            amountValueInBaseUnits: attributes.amount.valueInBaseUnits,
            currencyCode: attributes.amount.currencyCode,
            createdAt: attributes.createdAt,
            isHeld: attributes.status == "HELD"
        )
    }
}

struct UpAccountsResponse: Decodable {
    let data: [UpAccount]
}

struct UpAccount: Decodable {
    let id: String
    let attributes: Attributes

    struct Attributes: Decodable {
        let displayName: String
        let accountType: String     // "TRANSACTIONAL" | "SAVER"
    }
}
