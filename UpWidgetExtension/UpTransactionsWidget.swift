import WidgetKit
import SwiftUI

// MARK: - Palette

private enum Palette {
    static let accent = Color("AccentColor")            // Up orange
    static let incoming = Color(red: 0.20, green: 0.80, blue: 0.55)

    /// Card gradient, tuned per appearance.
    static func background(_ scheme: ColorScheme) -> LinearGradient {
        scheme == .dark
            ? LinearGradient(colors: [Color(red: 0.11, green: 0.11, blue: 0.13),
                                      Color(red: 0.07, green: 0.07, blue: 0.09)],
                             startPoint: .topLeading, endPoint: .bottomTrailing)
            : LinearGradient(colors: [Color(red: 1.0, green: 1.0, blue: 1.0),
                                      Color(red: 0.96, green: 0.96, blue: 0.98)],
                             startPoint: .topLeading, endPoint: .bottomTrailing)
    }
}

// A warm, friendly geometric look: SF Rounded everywhere.
private extension Font {
    static func rounded(_ size: CGFloat, _ weight: Font.Weight) -> Font {
        .system(size: size, weight: weight, design: .rounded)
    }
}

struct UpTransactionsWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: AppConfig.widgetKind, provider: Provider()) { entry in
            WidgetView(entry: entry)
        }
        .configurationDisplayName("Up Widget")
        .description("Your 3 most recent Up transactions.")
        .supportedFamilies([.systemSmall])
    }
}

struct WidgetView: View {
    let entry: FeedEntry
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        content
            .containerBackground(for: .widget) { Palette.background(scheme) }
    }

    @ViewBuilder private var content: some View {
        switch entry.state {
        case .needsSetup:
            MessageView(icon: "link", title: "Connect Up", text: "Open the app to link your account.")
        case .needsReauth:
            MessageView(icon: "exclamationmark.triangle.fill", title: "Reconnect", text: "Your token needs refreshing in the app.")
        case .empty(let name):
            MessageView(icon: "tray", title: "All quiet", text: name.isEmpty ? "No transactions yet." : "Nothing in \(name) yet.")
        case .ready(let feed):
            FeedView(feed: feed)
        }
    }
}

// MARK: - Feed

private struct FeedView: View {
    let feed: CachedFeed

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            header
            Spacer(minLength: 8)
            VStack(spacing: 10) {
                ForEach(Array(feed.transactions.prefix(3)), id: \.id) { txn in
                    TransactionRow(txn: txn)
                }
            }
            Spacer(minLength: 0)
        }
    }

    private var header: some View {
        HStack(spacing: 6) {
            Circle()
                .fill(Palette.accent)
                .frame(width: 8, height: 8)
                .shadow(color: Palette.accent.opacity(0.6), radius: 3)
            Text("RECENT")
                .font(.rounded(10, .bold))
                .tracking(1.4)
                .foregroundStyle(.secondary)
            Spacer()
            Text("up")
                .font(.rounded(13, .heavy))
                .foregroundStyle(Palette.accent)
        }
    }
}

private struct TransactionRow: View {
    let txn: Transaction

    private var initial: String {
        String(txn.description.trimmingCharacters(in: .whitespaces).first.map(String.init) ?? "?").uppercased()
    }

    private var isIncoming: Bool { !txn.isOutgoing }

    var body: some View {
        HStack(spacing: 9) {
            // Merchant initial chip — green tint for incoming, orange for spending.
            ZStack {
                RoundedRectangle(cornerRadius: 9, style: .continuous)
                    .fill((isIncoming ? Palette.incoming : Palette.accent).opacity(txn.isHeld ? 0.14 : 0.22))
                if isIncoming {
                    Image(systemName: "arrow.down.left")
                        .font(.rounded(12, .bold))
                        .foregroundStyle(Palette.incoming)
                } else {
                    Text(initial)
                        .font(.rounded(13, .bold))
                        .foregroundStyle(Palette.accent)
                }
            }
            .frame(width: 30, height: 30)

            VStack(alignment: .leading, spacing: 1) {
                Text(txn.description)
                    .font(.rounded(12.5, .semibold))
                    .lineLimit(1)
                    .foregroundStyle(.primary)
                HStack(spacing: 4) {
                    if txn.isHeld {
                        Image(systemName: "clock.fill")
                            .font(.system(size: 7.5))
                            .foregroundStyle(Palette.accent.opacity(0.8))
                    }
                    Text(txn.isHeld ? "Pending · \(txn.relativeTime)" : txn.relativeTime)
                        .font(.rounded(9.5, .medium))
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }
            }

            Spacer(minLength: 2)

            Text(txn.formattedAmount)
                .font(.rounded(12.5, .bold).monospacedDigit())
                .foregroundStyle(isIncoming ? Palette.incoming : .primary)
                .opacity(txn.isHeld ? 0.55 : 1)
                .lineLimit(1)
        }
    }
}

// MARK: - Empty / error states

private struct MessageView: View {
    let icon: String
    let title: String
    let text: String

    var body: some View {
        VStack(spacing: 7) {
            ZStack {
                Circle().fill(Palette.accent.opacity(0.18)).frame(width: 42, height: 42)
                Image(systemName: icon)
                    .font(.system(size: 18, weight: .semibold))
                    .foregroundStyle(Palette.accent)
            }
            Text(title)
                .font(.rounded(14, .bold))
                .foregroundStyle(.primary)
            Text(text)
                .font(.rounded(10.5, .medium))
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

#Preview(as: .systemSmall) {
    UpTransactionsWidget()
} timeline: {
    FeedEntry(date: Date(), state: .ready(Provider.sampleFeed))
    FeedEntry(date: Date(), state: .needsSetup)
}
