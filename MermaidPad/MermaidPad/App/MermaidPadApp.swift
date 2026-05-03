// MermaidPadApp.swift
// MermaidPad
//
// Application entry point.  DocumentGroup provides native open/save/autosave
// through the FileDocument protocol — no custom persistence layer needed for v1.

import SwiftUI

@main
struct MermaidPadApp: App {
    var body: some Scene {
        DocumentGroup(newDocument: MermaidDocument()) { config in
            MainSplitView(document: config.$document)
                .frame(minWidth: 900, minHeight: 600)
        }
        .commands {
            AppCommands()
        }
    }
}
