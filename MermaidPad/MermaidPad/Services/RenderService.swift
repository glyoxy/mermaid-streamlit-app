// RenderService.swift
// MermaidPad
//
// Actor-isolated render service for Mermaid → SVG.
//
// Render strategy (mirrors Python renderer.py):
//   1. Prefer global `mmdc`  (EnvironmentStatus.mmdcPath)
//   2. Fall back to `npx -y @mermaid-js/mermaid-cli@11.12.0`
//
// Only SVG output is produced in Slice 2.
// The actor serialises concurrent calls — a new render waits for the
// running one to finish rather than cancelling it.  The PreviewView
// debounce ensures only the latest edit actually reaches render().

import Foundation

// MARK: - Result / error types

struct RenderResult {
    let svgString: String
    let rendererUsed: String   // "mmdc" | "npx"
    let durationSeconds: Double
}

enum RenderError: Error, LocalizedError {

    case environmentBlocked(String)
    case temporaryFileError(String)
    case timeout
    case processFailed(exitCode: Int32, stderr: String, renderer: String)
    case outputUnreadable

    var errorDescription: String? {
        switch self {
        case .environmentBlocked(let summary):
            return "Cannot render — environment is not usable.\n\n\(summary)"

        case .temporaryFileError(let detail):
            return "Temporary file error: \(detail)"

        case .timeout:
            return "Render timed out (30 s). The diagram may be too complex, or npx is downloading the Mermaid CLI for the first time — try again in a moment."

        case .processFailed(let code, let stderr, let renderer):
            let detail = stderr.trimmingCharacters(in: .whitespacesAndNewlines)
            let body   = detail.isEmpty ? "(no output on stderr)" : detail
            return "[\(renderer)] exited with code \(code):\n\n\(body)"

        case .outputUnreadable:
            return "Render process exited successfully but the SVG output file could not be read."
        }
    }
}

// MARK: - RenderService

actor RenderService {

    static let shared = RenderService()

    private let probe           = EnvironmentProbe()
    private let renderTimeout: TimeInterval = 30

    // MARK: - Public API

    /// Render `source` to an SVG string.
    ///
    /// - Parameters:
    ///   - source: Raw Mermaid diagram source text.
    ///   - theme:  Mermaid theme token (default, dark, forest, neutral, base).
    /// - Returns: `RenderResult` containing the SVG string and metadata.
    /// - Throws:  `RenderError` on every failure path.
    func render(source: String, theme: String = "default") async throws -> RenderResult {

        let env = await probe.status()
        guard env.isUsable else {
            throw RenderError.environmentBlocked(env.summary)
        }

        // ── Temporary files ───────────────────────────────────────────────────
        let tmp      = FileManager.default.temporaryDirectory
        let uid      = UUID().uuidString
        let inputURL  = tmp.appendingPathComponent("mermaidpad_in_\(uid).mmd")
        let outputURL = tmp.appendingPathComponent("mermaidpad_out_\(uid).svg")

        defer {
            try? FileManager.default.removeItem(at: inputURL)
            try? FileManager.default.removeItem(at: outputURL)
        }

        guard let sourceData = source.data(using: .utf8) else {
            throw RenderError.temporaryFileError("Source could not be encoded as UTF-8.")
        }
        do {
            try sourceData.write(to: inputURL, options: .atomic)
        } catch {
            throw RenderError.temporaryFileError("Could not write input file: \(error.localizedDescription)")
        }

        let started = Date()

        // ── Strategy 1: global mmdc ───────────────────────────────────────────
        if let mmdcPath = env.mmdcPath {
            let result = try await Process.runAsync(
                launchPath: mmdcPath,
                arguments: mmdcArgs(input: inputURL.path, output: outputURL.path, theme: theme),
                environment: EnvironmentProbe.processEnvironment(),
                timeout: renderTimeout
            )
            return try buildResult(
                processResult: result,
                outputURL: outputURL,
                renderer: "mmdc",
                started: started
            )
        }

        // ── Strategy 2: npx fallback ──────────────────────────────────────────
        if let npxPath = env.npxPath {
            let result = try await Process.runAsync(
                launchPath: npxPath,
                arguments: npxArgs(input: inputURL.path, output: outputURL.path, theme: theme),
                environment: EnvironmentProbe.processEnvironment(),
                timeout: renderTimeout
            )
            return try buildResult(
                processResult: result,
                outputURL: outputURL,
                renderer: "npx",
                started: started
            )
        }

        // Should never reach here — isUsable would have been false.
        throw RenderError.environmentBlocked(env.summary)
    }

    // MARK: - Diagnostics

    /// Returns the current environment status without triggering a render.
    func environmentStatus() async -> EnvironmentStatus {
        await probe.status()
    }

    /// Force a fresh environment probe on the next call to render() or
    /// environmentStatus().  Call this if the user installs Node/mmdc at
    /// runtime and wants immediate recognition.
    func invalidateEnvironmentCache() async {
        await probe.invalidate()
    }

    // MARK: - Private helpers

    private func mmdcArgs(input: String, output: String, theme: String) -> [String] {
        ["-i", input, "-o", output, "-t", theme, "-b", "transparent"]
    }

    private func npxArgs(input: String, output: String, theme: String) -> [String] {
        // -y  — accept install prompt automatically
        ["-y", "@mermaid-js/mermaid-cli@11.12.0",
         "-i", input, "-o", output, "-t", theme, "-b", "transparent"]
    }

    private func buildResult(
        processResult: ProcessResult,
        outputURL: URL,
        renderer: String,
        started: Date
    ) throws -> RenderResult {

        if processResult.timedOut {
            throw RenderError.timeout
        }

        guard processResult.exitCode == 0 else {
            throw RenderError.processFailed(
                exitCode: processResult.exitCode,
                stderr: processResult.stderr,
                renderer: renderer
            )
        }

        guard
            let svgData   = try? Data(contentsOf: outputURL),
            let svgString = String(data: svgData, encoding: .utf8),
            !svgString.isEmpty
        else {
            throw RenderError.outputUnreadable
        }

        return RenderResult(
            svgString: svgString,
            rendererUsed: renderer,
            durationSeconds: Date().timeIntervalSince(started)
        )
    }
}
