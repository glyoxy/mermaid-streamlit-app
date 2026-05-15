// ValidationBanner.swift
// MermaidPad
//
// Slice 3: inline banner displayed between the editor toolbar and the
// TextEditor.  Shows the lead issue (highest severity) from a ValidationResult.
//
// The banner is dismissible per-session via the ✕ button.  It reappears
// automatically whenever the ValidationResult changes — so fixing the
// source clears the banner, and new errors bring it back.

import SwiftUI

struct ValidationBanner: View {

    let result: ValidationResult

    @State private var dismissed = false

    var body: some View {
        if let issue = result.leadIssue, !dismissed {
            HStack(alignment: .top, spacing: 8) {

                Image(systemName: iconName(for: issue.severity))
                    .foregroundStyle(tint(for: issue.severity))
                    .font(.system(size: 13, weight: .semibold))
                    .padding(.top, 1)

                VStack(alignment: .leading, spacing: 2) {
                    Text(issue.message)
                        .font(.caption)
                        .foregroundStyle(.primary)
                        .fixedSize(horizontal: false, vertical: true)

                    if result.issues.count > 1 {
                        let extra = result.issues.count - 1
                        Text("+ \(extra) more issue\(extra == 1 ? "" : "s")")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                }

                Spacer()

                Button {
                    dismissed = true
                } label: {
                    Image(systemName: "xmark")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .padding(.top, 1)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(background(for: issue.severity))
            .onChange(of: result.highestSeverity) { _, _ in
                // Re-show only when the severity level changes (e.g. warning → error,
                // or issues appear/disappear), not on every source keystroke that
                // produces the same severity of issues.
                dismissed = false
            }
        }
    }

    // MARK: - Appearance helpers

    private func iconName(for severity: ValidationSeverity) -> String {
        switch severity {
        case .error:   return "xmark.circle.fill"
        case .warning: return "exclamationmark.triangle.fill"
        }
    }

    private func tint(for severity: ValidationSeverity) -> Color {
        switch severity {
        case .error:   return .red
        case .warning: return .orange
        }
    }

    private func background(for severity: ValidationSeverity) -> Color {
        switch severity {
        case .error:   return Color.red.opacity(0.07)
        case .warning: return Color.orange.opacity(0.07)
        }
    }
}

// MARK: - Preview

#Preview("Error") {
    ValidationBanner(result: ValidationResult(issues: [
        ValidationIssue(
            severity: .error, rule: .unknownType,
            message: "Unrecognised diagram type. The first line must declare the type."
        )
    ]))
    .frame(width: 420)
}

#Preview("Warning + overflow") {
    ValidationBanner(result: ValidationResult(issues: [
        ValidationIssue(
            severity: .warning, rule: .nodeCountExceeded,
            message: "Estimated node count (145) exceeds 120. Large diagrams may render slowly."
        ),
        ValidationIssue(
            severity: .warning, rule: .sourceTooLong,
            message: "Source has 610 lines (limit: 500)."
        )
    ]))
    .frame(width: 420)
}

#Preview("No issues") {
    ValidationBanner(result: .valid)
        .frame(width: 420)
}
