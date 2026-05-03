// AppCommands.swift
// MermaidPad
//
// Menu bar extensions.  Only the skeleton is provided in Slice 1; rendering
// and export commands will be wired up in later slices.

import SwiftUI

struct AppCommands: Commands {
    var body: some Commands {
        // ── View menu additions ──────────────────────────────────────────────
        CommandGroup(after: .toolbar) {
            Divider()
            Button("Reset Editor Layout") {
                // Slice 2: post notification to reset NavigationSplitView visibility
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
