import SwiftUI
import WidgetKit

struct ContentView: View {
    @State private var tokenInput: String = ""
    @State private var hasToken: Bool = Keychain.readToken()?.isEmpty == false
    @State private var status: Status = .idle
    @State private var accountName: String = ""
    @State private var lastFetch: Date? = FeedCache.load()?.fetchedAt
    @State private var didAutoFetch = false

    enum Status: Equatable {
        case idle, working, connected(String), failed(String)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            header

            if hasToken {
                connectedPanel
            } else {
                connectPanel
            }

            Spacer(minLength: 0)
            footer
        }
        .padding(22)
        .onAppear {
            if let feed = FeedCache.load() {
                accountName = feed.accountName
                lastFetch = feed.fetchedAt
            }
            // Fetch on launch if we already have a token, so the app and widget stay fresh
            // without needing a manual Refresh. Once per launch.
            if hasToken && !didAutoFetch {
                didAutoFetch = true
                status = .working
                Task { await doFetch() }
            }
        }
    }

    private var header: some View {
        HStack(spacing: 10) {
            RoundedRectangle(cornerRadius: 7, style: .continuous)
                .fill(Color.accentColor)
                .frame(width: 26, height: 26)
            VStack(alignment: .leading, spacing: 1) {
                Text("Up Widget").font(.headline)
                Text("Recent transactions on your desktop").font(.caption).foregroundStyle(.secondary)
            }
        }
    }

    // MARK: - Not connected

    private var connectPanel: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Connect your Up account").font(.subheadline.weight(.semibold))
            Text("Paste a Personal Access Token from the Up app (Account → API).")
                .font(.caption).foregroundStyle(.secondary)
            SecureField("up:yeah:…", text: $tokenInput)
                .textFieldStyle(.roundedBorder)
                .onSubmit(connect)
            HStack {
                Button("Connect", action: connect)
                    .buttonStyle(.borderedProminent)
                    .disabled(tokenInput.isEmpty || status == .working)
                if case .working = status { ProgressView().controlSize(.small) }
            }
            statusLine
        }
    }

    // MARK: - Connected

    private var connectedPanel: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Image(systemName: "checkmark.circle.fill").foregroundStyle(.green)
                Text(accountName.isEmpty ? "Connected" : "Connected · \(accountName)")
                    .font(.subheadline.weight(.semibold))
            }
            if let lastFetch {
                Text("Last updated \(lastFetch.formatted(.relative(presentation: .named)))")
                    .font(.caption).foregroundStyle(.secondary)
            } else {
                Text("No data fetched yet — hit Refresh.")
                    .font(.caption).foregroundStyle(.secondary)
            }

            HStack(spacing: 10) {
                Button(action: refresh) {
                    Label("Refresh now", systemImage: "arrow.clockwise")
                }
                .buttonStyle(.borderedProminent)
                .disabled(status == .working)
                if case .working = status { ProgressView().controlSize(.small) }
                Button("Remove token", role: .destructive, action: removeToken)
            }
            statusLine

            Text("Add the widget from Notification Center or the desktop (right-click the desktop → Edit Widgets → Up Widget).")
                .font(.caption2).foregroundStyle(.tertiary)
        }
    }

    @ViewBuilder private var statusLine: some View {
        switch status {
        case .failed(let msg):
            Text(msg).font(.caption).foregroundStyle(.red)
        case .connected(let msg):
            Text(msg).font(.caption).foregroundStyle(.green)
        default:
            EmptyView()
        }
    }

    private var footer: some View {
        Text("Your token is stored only in the Mac Keychain. Transaction data stays on this device.")
            .font(.caption2).foregroundStyle(.tertiary)
    }

    // MARK: - Actions

    private func connect() {
        let token = tokenInput.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !token.isEmpty else { return }
        status = .working
        Task {
            let ok = await UpAPI(token: token).validate()
            if ok {
                Keychain.saveToken(token)
                hasToken = true
                tokenInput = ""
                status = .connected("Token saved.")
                await doFetch()
            } else {
                status = .failed("That token didn't work. Check you copied the whole thing.")
            }
        }
    }

    private func refresh() {
        status = .working
        Task { await doFetch() }
    }

    private func doFetch() async {
        do {
            let feed = try await UpAPI.fetchFeed()
            FeedCache.save(feed)
            accountName = feed.accountName
            lastFetch = feed.fetchedAt
            WidgetCenter.shared.reloadAllTimelines()
            status = .connected("Updated \(feed.transactions.count) transactions.")
        } catch {
            status = .failed((error as? LocalizedError)?.errorDescription ?? error.localizedDescription)
        }
    }

    private func removeToken() {
        Keychain.deleteToken()
        hasToken = false
        accountName = ""
        lastFetch = nil
        status = .idle
        WidgetCenter.shared.reloadAllTimelines()
    }
}

#Preview {
    ContentView()
}
