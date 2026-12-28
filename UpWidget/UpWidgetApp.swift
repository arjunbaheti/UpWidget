import SwiftUI

@main
struct UpWidgetApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .frame(minWidth: 420, idealWidth: 460, minHeight: 360)
        }
        .windowResizability(.contentSize)
    }
}
