// MermaidPadApp.swift
// MermaidPad
//
// Application entry point.  Two DocumentGroup scenes:
//   1. Mermaid (.mermaid / .md / plain text) — opens MainSplitView
//   2. diagrams.net (.drawio) — opens DrawioContentView
//
// Each scene has independent open/save/autosave through FileDocument.

import SwiftUI

@main
struct MermaidPadApp: App {
    var body: some Scene {

        // ── Mermaid editor ────────────────────────────────────────────────
        DocumentGroup(newDocument: MermaidDocument()) { config in
            MainSplitView(document: config.$document)
                .frame(minWidth: 900, minHeight: 600)
        }
        .commands {
            AppCommands()
        }

        // ── diagrams.net editor ───────────────────────────────────────────
        DocumentGroup(newDocument: DrawioDocument()) { config in
            DrawioContentView(document: config.$document)
        }
    }
}
