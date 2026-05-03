// RendererDiagnosticsView.swift
// MermaidPad
//
// Read-only renderer environment diagnostics with an explicit refresh action.

import SwiftUI

struct RendererDiagnosticsView: View {

    @Environment(\.dismiss) private var dismiss
    @State private var status: EnvironmentStatus?
    @State private var isRefreshing = false

    var body: some View {
        VStack(spacing: 0) {
            header
            Divider()
            content
        }
        .frame(minWidth: 560, minHeight: 420)
        .task {
            await loadStatus(refresh: false)
        }
    }

    private var header: some View {
        HStack(spacing: 12) {
            Image(systemName: readinessIcon)
                .font(.title2)
                .foregroundStyle(readinessColor)
                .frame(width: 28)

            VStack(alignment: .leading, spacing: 2) {
                Text("Renderer Diagnostics")
                    .font(.headline)
                Text(status?.summary ?? "Checking renderer environment...")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            Spacer()

            Button {
                Task { await loadStatus(refresh: true) }
            } label: {
                Label("Refresh", systemImage: "arrow.clockwise")
            }
            .disabled(isRefreshing)

            Button("Done") {
                dismiss()
            }
            .keyboardShortcut(.defaultAction)
        }
        .padding(16)
    }

    @ViewBuilder
    private var content: some View {
        if let status {
            List(status.checks.indices, id: \.self) { index in
                checkRow(status.checks[index])
            }
            .listStyle(.inset)
        } else {
            VStack(spacing: 12) {
                ProgressView()
                Text("Checking Node.js, npx, and Mermaid CLI...")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    private func checkRow(_ check: EnvironmentCheck) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: icon(for: check.status))
                .foregroundStyle(color(for: check.status))
                .frame(width: 22)

            VStack(alignment: .leading, spacing: 4) {
                Text(check.name)
                    .font(.subheadline.weight(.medium))
                Text(check.detail)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .textSelection(.enabled)

                if let remediation = check.remediation {
                    Text(remediation)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .textSelection(.enabled)
                        .padding(.top, 2)
                }
            }
        }
        .padding(.vertical, 6)
    }

    @MainActor
    private func loadStatus(refresh: Bool) async {
        isRefreshing = true
        if refresh {
            await RenderService.shared.invalidateEnvironmentCache()
        }
        status = await RenderService.shared.environmentStatus()
        isRefreshing = false
    }

    private var readinessIcon: String {
        switch status?.readiness {
        case .ready: return "checkmark.circle.fill"
        case .degraded: return "exclamationmark.triangle.fill"
        case .blocked: return "xmark.octagon.fill"
        case nil: return "gearshape"
        }
    }

    private var readinessColor: Color {
        switch status?.readiness {
        case .ready: return .green
        case .degraded: return .orange
        case .blocked: return .red
        case nil: return .secondary
        }
    }

    private func icon(for status: EnvironmentCheck.CheckStatus) -> String {
        switch status {
        case .ok: return "checkmark.circle.fill"
        case .warning: return "exclamationmark.triangle.fill"
        case .error: return "xmark.octagon.fill"
        }
    }

    private func color(for status: EnvironmentCheck.CheckStatus) -> Color {
        switch status {
        case .ok: return .green
        case .warning: return .orange
        case .error: return .red
        }
    }
}

#Preview {
    RendererDiagnosticsView()
}
