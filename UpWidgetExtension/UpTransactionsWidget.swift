import WidgetKit
import SwiftUI

struct UpTransactionsWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: AppConfig.widgetKind, provider: Provider()) { entry in
            WidgetView(entry: entry)
                .containerBackground(for: .widget) { Color("WidgetBackground") }
        }
        .configurationDisplayName("Up Widget")
        .description("Your 3 most recent Up transactions.")
        .supportedFamilies([.systemSmall])
    }
}

struct WidgetView: View {
    let entry: FeedEntry

    var body: some View {
        switch entry.state {
        case .needsSetup:
            MessageView(icon: "link", text: "Open the app to connect your Up account.")
        case .needsReauth:
            MessageView(icon: "exclamationmark.triangle", text: "Reconnect in the app.")
        case .empty(let name):
            MessageView(icon: "tray", text: name.isEmpty ? "No transactions to show." : "No transactions in \(name).")
        case .ready(let feed):
            FeedView(feed: feed)
        }
    }
}

private struct FeedView: View {
    let feed: CachedFeed

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("Recent")
                    .font(.caption2.weight(.semibold))
                    .foregroundStyle(.secondary)
                Spacer()
                Circle().fill(Color.accentColor).frame(width: 7, height: 7)
            }
            .padding(.bottom, 6)

            ForEach(Array(feed.transactions.prefix(3).enumerated()), id: \.element.id) { index, txn in
                TransactionRow(txn: txn)
                if index < min(feed.transactions.count, 3) - 1 {
                    Divider().opacity(0.4).padding(.vertical, 5)
                }
            }
            Spacer(minLength: 0)
        }
        .padding(2)
    }
}

private struct TransactionRow: View {
    let txn: Transaction

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            VStack(alignment: .leading, spacing: 1) {
                Text(txn.description)
                    .font(.caption.weight(.medium))
                    .lineLimit(1)
                HStack(spacing: 3) {
                    if txn.isHeld {
                        Image(systemName: "clock")
                            .font(.system(size: 8))
                            .foregroundStyle(.secondary)
                    }
                    Text(txn.relativeTime)
                        .font(.system(size: 9))
                        .foregroundStyle(.secondary)
                }
            }
            Spacer(minLength: 2)
            Text(txn.formattedAmount)
                .font(.caption2.weight(.semibold).monospacedDigit())
                .foregroundStyle(txn.isOutgoing ? Color.primary : Color.green)
                .opacity(txn.isHeld ? 0.6 : 1)
                .lineLimit(1)
        }
    }
}

private struct MessageView: View {
    let icon: String
    let text: String

    var body: some View {
        VStack(spacing: 8) {
            Image(systemName: icon)
                .font(.title2)
                .foregroundStyle(Color.accentColor)
            Text(text)
                .font(.caption)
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
