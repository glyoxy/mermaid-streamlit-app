// Process+Async.swift
// MermaidPad
//
// Async wrapper for Foundation.Process.
// Captures stdout, stderr, exit code, and a timedOut flag.
// The terminationHandler bridges the callback world into Swift concurrency.
// Thread safety for the timedOut flag is handled by NSLock — the lock is
// cheap and only contested in the rare edge case where natural exit and
// the timeout DispatchWorkItem race simultaneously.

import Foundation

// MARK: - Result type

struct ProcessResult {
    let stdout: String
    let stderr: String
    let exitCode: Int32
    let timedOut: Bool
}

// MARK: - Error type

enum ProcessRunError: Error, LocalizedError {
    case launchFailed(underlying: Error)

    var errorDescription: String? {
        switch self {
        case .launchFailed(let error):
            return "Failed to launch process: \(error.localizedDescription)"
        }
    }
}

// MARK: - Thread-safe boolean (used internally for timeout tracking)

private final class TimeoutFlag: @unchecked Sendable {
    private let lock = NSLock()
    private var _value = false

    func set() {
        lock.lock(); _value = true; lock.unlock()
    }

    var value: Bool {
        lock.lock(); defer { lock.unlock() }; return _value
    }
}

// MARK: - Async extension

extension Process {

    /// Run an executable asynchronously and return its captured output.
    ///
    /// - Parameters:
    ///   - launchPath: Absolute path to the executable.
    ///   - arguments:  Arguments forwarded verbatim.
    ///   - timeout:    Wall-clock seconds before the process is killed.
    ///                 Pass `TimeInterval.infinity` to disable.
    /// - Returns: `ProcessResult` with stdout, stderr, exit code, and timedOut.
    /// - Throws:  `ProcessRunError.launchFailed` if the process cannot be started.
    static func runAsync(
        launchPath: String,
        arguments: [String],
        environment: [String: String]? = nil,
        timeout: TimeInterval = 30
    ) async throws -> ProcessResult {

        try await withCheckedThrowingContinuation { continuation in

            let process = Process()
            process.executableURL = URL(fileURLWithPath: launchPath)
            process.arguments = arguments
            if let environment {
                process.environment = environment
            }

            let stdoutPipe = Pipe()
            let stderrPipe = Pipe()
            process.standardOutput = stdoutPipe
            process.standardError  = stderrPipe

            // Thread-safe timeout flag — contested only in a tight race.
            // @unchecked Sendable because synchronisation is manual (NSLock).
            let flag = TimeoutFlag()

            // Timeout work item — fires on a background queue after `timeout` seconds.
            let timeoutItem = DispatchWorkItem {
                flag.set()
                process.terminate()
            }

            process.terminationHandler = { proc in
                // Cancel the timeout if the process exited before it fired.
                timeoutItem.cancel()

                // readDataToEndOfFile() is safe here because the process has
                // already exited, so the write-end of each pipe is closed.
                let stdoutData = stdoutPipe.fileHandleForReading.readDataToEndOfFile()
                let stderrData = stderrPipe.fileHandleForReading.readDataToEndOfFile()

                continuation.resume(returning: ProcessResult(
                    stdout: String(data: stdoutData, encoding: .utf8) ?? "",
                    stderr: String(data: stderrData, encoding: .utf8) ?? "",
                    exitCode: proc.terminationStatus,
                    timedOut: flag.value
                ))
            }

            do {
                try process.run()
                if timeout.isFinite {
                    DispatchQueue.global(qos: .utility).asyncAfter(
                        deadline: .now() + timeout,
                        execute: timeoutItem
                    )
                }
            } catch {
                timeoutItem.cancel()
                continuation.resume(throwing: ProcessRunError.launchFailed(underlying: error))
            }
        }
    }
}
