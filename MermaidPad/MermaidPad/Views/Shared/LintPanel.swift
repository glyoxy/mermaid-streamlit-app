// LintPanel.swift
// MermaidPad
//
// Collapsible lint issue list for editor and render failure contexts.

import SwiftUI

struct LintPanel: View {

    let issues: [LintIssue]
    var title = "Lint"
    var emptyMessage = "No lint issues"
    var onSelectIssue: ((LintIssue) -> Void)? = nil

    @State private var isExpanded = true
    @State private var selectedIssueID: LintIssue.ID?

    var body: some View {
        VStack(spacing: 0) {
            Button {
                isExpanded.toggle()
            } label: {
                HStack(spacing: 8) {
                    Image(systemName: isExpanded ? "chevron.down" : "chevron.right")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(.secondary)
                        .frame(width: 12)

                    Label(title, systemImage: headerIcon)
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(headerColor)

                    Text(summaryText)
                        .font(.caption)
                        .foregroundStyle(.secondary)

                    Spacer()
                }
                .contentShape(Rectangle())
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
            }
            .buttonStyle(.plain)

            if isExpanded {
                Divider()
                if issues.isEmpty {
                    HStack(spacing: 8) {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundStyle(.green)
                        Text(emptyMessage)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        Spacer()
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                } else {
                    VStack(spacing: 0) {
                        ForEach(issues) { issue in
                            issueRow(issue)
                            if issue.id != issues.last?.id {
                                Divider().padding(.leading, 38)
                            }
                        }
                    }
                }
            }
        }
        .background(Color(.controlBackgroundColor))
    }

    private var headerIcon: String {
        if issues.contains(where: { $0.severity == .error }) {
            return "xmark.circle.fill"
        }
        if issues.contains(where: { $0.severity == .warning }) {
            return "exclamationmark.triangle.fill"
        }
        return "checkmark.circle.fill"
    }

    private var headerColor: Color {
        if issues.contains(where: { $0.severity == .error }) {
            return .red
        }
        if issues.contains(where: { $0.severity == .warning }) {
            return .orange
        }
        return .green
    }

    private var summaryText: String {
        guard !issues.isEmpty else { return emptyMessage }
        let errors = issues.filter { $0.severity == .error }.count
        let warnings = issues.filter { $0.severity == .warning }.count

        if errors > 0 && warnings > 0 {
            return "\(errors) error\(errors == 1 ? "" : "s"), \(warnings) warning\(warnings == 1 ? "" : "s")"
        }
        if errors > 0 {
            return "\(errors) error\(errors == 1 ? "" : "s")"
        }
        return "\(warnings) warning\(warnings == 1 ? "" : "s")"
    }

    private func issueRow(_ issue: LintIssue) -> some View {
        Button {
            selectedIssueID = issue.id
            onSelectIssue?(issue)
        } label: {
            HStack(alignment: .top, spacing: 10) {
                Image(systemName: icon(for: issue.severity))
                    .foregroundStyle(color(for: issue.severity))
                    .frame(width: 18)

                VStack(alignment: .leading, spacing: 3) {
                    Text(issue.message)
                        .font(.caption)
                        .foregroundStyle(.primary)
                        .fixedSize(horizontal: false, vertical: true)

                    if let line = issue.line {
                        Text("Line \(line)")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                }

                Spacer()
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(selectedIssueID == issue.id ? Color.accentColor.opacity(0.12) : Color.clear)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }

    private func icon(for severity: LintSeverity) -> String {
        switch severity {
        case .error: return "xmark.circle.fill"
        case .warning: return "exclamationmark.triangle.fill"
        }
    }

    private func color(for severity: LintSeverity) -> Color {
        switch severity {
        case .error: return .red
        case .warning: return .orange
        }
    }
}

#Preview {
    LintPanel(issues: [
        LintIssue(id: "a", severity: .error, message: "Missing diagram type.", line: 1),
        LintIssue(id: "b", severity: .warning, message: "Duplicate node ID \"A\".", line: 4)
    ])
    .frame(width: 460)
}
