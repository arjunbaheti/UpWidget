import Foundation

enum UpError: LocalizedError {
    case noToken
    case unauthorized
    case noTransactionalAccount
    case http(Int)
    case network(String)
    case decoding(String)

    var errorDescription: String? {
        switch self {
        case .noToken: return "No Up token set."
        case .unauthorized: return "Token invalid or expired."
        case .noTransactionalAccount: return "No transactional account found."
        case .http(let code): return "Up returned HTTP \(code)."
        case .network(let m): return m
        case .decoding(let m): return "Couldn't read Up's response: \(m)"
        }
    }
}

/// Minimal Up Bank API client: validate a token, find the transactional account, fetch the
/// most recent transactions. Single-user; the token comes from the Keychain.
struct UpAPI {
    static let base = URL(string: "https://api.up.com.au/api/v1")!

    let token: String

    private func request(_ path: String, query: [URLQueryItem] = []) -> URLRequest {
        var comps = URLComponents(url: UpAPI.base.appendingPathComponent(path), resolvingAgainstBaseURL: false)!
        if !query.isEmpty { comps.queryItems = query }
        var req = URLRequest(url: comps.url!)
        req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        req.timeoutInterval = 20
        return req
    }

    private func decoder() -> JSONDecoder {
        let d = JSONDecoder()
        d.dateDecodingStrategy = .iso8601
        return d
    }

    private func send<T: Decodable>(_ req: URLRequest, as type: T.Type) async throws -> T {
        let (data, response): (Data, URLResponse)
        do {
            (data, response) = try await URLSession.shared.data(for: req)
        } catch {
            throw UpError.network(error.localizedDescription)
        }
        guard let http = response as? HTTPURLResponse else { throw UpError.network("No response.") }
        switch http.statusCode {
        case 200...299: break
        case 401: throw UpError.unauthorized
        default: throw UpError.http(http.statusCode)
        }
        do {
            return try decoder().decode(T.self, from: data)
        } catch {
            throw UpError.decoding(error.localizedDescription)
        }
    }

    /// GET /util/ping — true if the token is valid.
    func validate() async -> Bool {
        var req = request("util/ping")
        req.httpMethod = "GET"
        guard let (_, response) = try? await URLSession.shared.data(for: req),
              let http = response as? HTTPURLResponse else { return false }
        return (200...299).contains(http.statusCode)
    }

    /// First TRANSACTIONAL account (id, display name).
    func transactionalAccount() async throws -> (id: String, name: String) {
        let res = try await send(request("accounts"), as: UpAccountsResponse.self)
        guard let acc = res.data.first(where: { $0.attributes.accountType == "TRANSACTIONAL" }) ?? res.data.first else {
            throw UpError.noTransactionalAccount
        }
        return (acc.id, acc.attributes.displayName)
    }

    /// The `count` most recent transactions for an account, newest first.
    func recentTransactions(accountId: String, count: Int) async throws -> [Transaction] {
        let res = try await send(request("accounts/\(accountId)/transactions",
                                         query: [URLQueryItem(name: "page[size]", value: String(count))]),
                                 as: UpTransactionsResponse.self)
        return res.data.map { $0.toTransaction() }
    }

    /// One call used by both the app and the widget: find account, fetch transactions, return a feed.
    static func fetchFeed() async throws -> CachedFeed {
        guard let token = Keychain.readToken(), !token.isEmpty else { throw UpError.noToken }
        let api = UpAPI(token: token)
        let account = try await api.transactionalAccount()
        let txns = try await api.recentTransactions(accountId: account.id, count: AppConfig.transactionCount)
        return CachedFeed(transactions: txns, fetchedAt: Date(), accountName: account.name)
    }
}
