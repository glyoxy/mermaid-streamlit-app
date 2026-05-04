// AppCommands.swift
// MermaidPad
//
// Menu bar extensions.

import SwiftUI

extension Notification.Name {
    static let resetEditorLayout = Notification.Name("com.mermaidpad.resetEditorLayout")
}

struct AppCommands: Commands {
    var body: some Commands {
        // ── View menu additions ──────────────────────────────────────────────
        CommandGroup(after: .toolbar) {
            Divider()
            Button("Reset Editor Layout") {
                NotificationCenter.default.post(name: .resetEditorLayout, object: nil)
            }
            .keyboardShortcut("0", modifiers: [.command, .option])
        }

        // ── Diagram menu (placeholder) ───────────────────────────────────────
        CommandMenu("Diagram") {
            Button("Render") {
                // Slice 2: trigger render intent
            }
            .keyboardShortcut("r", modifiers: .command)
            .disabled(true) // enabled in Slice 2

            Divider()

            Button("Export as SVG…") {
                // Slice 3
            }
            .disabled(true)

            Button("Export as PNG…") {
                // Slice 3
            }
            .disabled(true)

            Button("Export as PDF…") {
                // Slice 3
            }
            .disabled(true)

            Divider()

            Button("Validate Diagram") {
                // Slice 3: run DiagramValidator
            }
            .keyboardShortcut("k", modifiers: .command)
            .disabled(true)
        }
    }
}
