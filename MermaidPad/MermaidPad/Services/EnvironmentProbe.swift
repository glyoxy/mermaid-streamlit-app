// EnvironmentProbe.swift
// MermaidPad
//
// Probes the host environment for Node.js, npx, and mmdc.
// Mirrors Python detect_environment() in app/renderer.py.
//
// Readiness levels:
//   .ready    — global mmdc found
//   .degraded — mmdc absent, but npx available (fallback active)
//   .blocked  — neither node nor npx found; rendering is impossible
//
// Results are cached on first probe and invalidated only on explicit reset.

import Foundation

// MARK: - Public types

enum EnvironmentReadiness: Equatable {
    case ready
    case degraded
    case blocked
}

struct EnvironmentCheck {
    enum CheckStatus { case ok, warning, error }

    let name: String
    let status: CheckStatus
    let detail: String
    let remediation: String?
}

struct EnvironmentStatus {
    let nodePath: String?
    let nodeVersion: String?
    let npxPath: String?
    let mmdcPath: String?
    let readiness: EnvironmentReadiness
    let checks: [EnvironmentCheck]

    var isUsable: Bool { readiness != .blocked }

    var summary: String {
        switch readiness {
        case .ready:
            return "Ready — mmdc found at \(mmdcPath ?? "unknown")"
        case .degraded:
            return "Degraded — mmdc not installed globally; using npx fallback"
        case .blocked:
            return "Blocked — Node.js and npx not found on PATH"
        }
    }
}

// MARK: - EnvironmentProbe actor

actor EnvironmentProbe {

    private var cached: EnvironmentStatus?

    static let executableSearchPath = [
        "/opt/homebrew/bin",
        "/opt/homebrew/sbin",
        "/usr/local/bin",
        "/usr/local/sbin",
        "/usr/bin",
        "/bin",
        "/usr/sbin",
        "/sbin"
    ].joined(separator: ":")

    static func processEnvironment() -> [String: String] {
        var env = ProcessInfo.processInfo.environment
        let existingPath = env["PATH"] ?? ""
        env["PATH"] = existingPath.isEmpty
            ? executableSearchPath
            : "\(executableSearchPath):\(existingPath)"
        return env
    }

    /// Returns a cached result, or probes the environment if the cache is cold.
    func status() async -> EnvironmentStatus {
        if let cached { return cached }
        let result = await probe()
        cached = result
        return result
    }

    /// Force a fresh probe on next call to `status()`.
    func invalidate() {
        cached = nil
    }

    // MARK: - Probe logic

    private func probe() async -> EnvironmentStatus {
        var checks: [EnvironmentCheck] = []

        // ── Node.js ───────────────────────────────────────────────────────────
        let nodePath = await which("node")
        let nodeVersion = nodePath.flatMap { _ in nil as String? }  // probed below
        var nodeVer: String?
        if let path = nodePath {
            nodeVer = await queryVersion(executable: path, flag: "--version")
            checks.append(EnvironmentCheck(
                name: "Node.js",
                status: .ok,
                detail: "Found at \(path)" + (nodeVer.map { " (\($0))" } ?? ""),
                remediation: nil
            ))
        } else {
            checks.append(EnvironmentCheck(
                name: "Node.js",
                status: .error,
                detail: "Not found on PATH",
                remediation: "Install Node.js from https://nodejs.org — required for Mermaid rendering."
            ))
        }
        _ = nodeVersion  // suppress unused warning; actual version captured in nodeVer

        // ── npx ───────────────────────────────────────────────────────────────
        let npxPath = await which("npx")
        if let path = npxPath {
            let ver = await queryVersion(executable: path, flag: "--version")
            checks.append(EnvironmentCheck(
                name: "npx",
                status: .ok,
                detail: "Found at \(path)" + (ver.map { " (\($0))" } ?? ""),
                remediation: nil
            ))
        } else {
            checks.append(EnvironmentCheck(
                name: "npx",
                status: nodePath != nil ? .warning : .error,
                detail: "Not found on PATH",
                remediation: "npx ships with Node.js ≥ 5.2 — update your Node installation."
            ))
        }

        // ── mmdc ──────────────────────────────────────────────────────────────
        let mmdcPath = await which("mmdc")
        if let path = mmdcPath {
            let ver = await queryVersion(executable: path, flag: "--version")
            checks.append(EnvironmentCheck(
                name: "mmdc (Mermaid CLI)",
                status: .ok,
                detail: "Found at \(path)" + (ver.map { " (\($0))" } ?? ""),
                remediation: nil
            ))
        } else {
            let hasNpx = npxPath != nil
            checks.append(EnvironmentCheck(
                name: "mmdc (Mermaid CLI)",
                status: hasNpx ? .warning : .error,
                detail: "Not installed globally",
                remediation: hasNpx
                    ? "npx fallback is active — no action required. To install globally: npm install -g @mermaid-js/mermaid-cli"
                    : "Install Node.js first, then: npm install -g @mermaid-js/mermaid-cli"
            ))
        }

        // ── Readiness ─────────────────────────────────────────────────────────
        let readiness: EnvironmentReadiness
        if mmdcPath != nil {
            readiness = .ready
        } else if npxPath != nil {
            readiness = .degraded
        } else {
            readiness = .blocked
        }

        return EnvironmentStatus(
            nodePath: nodePath,
            nodeVersion: nodeVer,
            npxPath: npxPath,
            mmdcPath: mmdcPath,
            readiness: readiness,
            checks: checks
        )
    }

    // MARK: - Helpers

    /// Resolve an executable name to an absolute path.
    ///
    /// Checks common Homebrew and system locations first to avoid spawning a
    /// subprocess when unnecessary, then falls back to `/usr/bin/which`.
    private func which(_ name: String) async -> String? {
        let candidates = [
            "/opt/homebrew/bin/\(name)",
            "/usr/local/bin/\(name)",
            "/usr/bin/\(name)",
        ]
        for path in candidates {
            if FileManager.default.isExecutableFile(atPath: path) {
                return path
            }
        }
        guard
            let result = try? await Process.runAsync(
                launchPath: "/usr/bin/which",
                arguments: [name],
                environment: Self.processEnvironment(),
                timeout: 5
            ),
            result.exitCode == 0
        else { return nil }

        let found = result.stdout.trimmingCharacters(in: .whitespacesAndNewlines)
        return found.isEmpty ? nil : found
    }

    /// Ask an executable for its version string (e.g. `node --version`).
    private func queryVersion(executable: String, flag: String) async -> String? {
        guard
            let result = try? await Process.runAsync(
                launchPath: executable,
                arguments: [flag],
                environment: Self.processEnvironment(),
                timeout: 5
            ),
            result.exitCode == 0
        else { return nil }

        return result.stdout.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}
