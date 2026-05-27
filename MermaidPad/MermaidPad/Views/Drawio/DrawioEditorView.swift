// DrawioEditorView.swift
// MermaidPad
//
// WKWebView wrapper that embeds the diagrams.net editor via the official
// embed.diagrams.net postMessage protocol.
//
// Architecture
// ──────────────────────────────────────────────────────────────────────
// • A local HTML bridge page is loaded into WKWebView.  The page contains
//   an <iframe> pointing at embed.diagrams.net and re-dispatches all
//   postMessage traffic between the iframe and Swift.
//
// • Swift → JS  :  evaluateJavaScript("loadXML(<json>)")
//                  evaluateJavaScript("requestExport('<format>')")
//
// • JS → Swift  :  WKScriptMessageHandler named "drawioEvents"
//                  payload: JSON string of the diagrams.net event object
//
// Retain-cycle avoidance
// ──────────────────────────────────────────────────────────────────────
// WKUserContentController strongly retains its message handlers.
// WeakMessageHandler wraps the Coordinator with a weak reference so the
// WKWebView ↔ Coordinator cycle is broken on deinit.

import SwiftUI
import WebKit

// MARK: - DrawioEditorView

struct DrawioEditorView: NSViewRepresentable {

    /// The document XML to display / edit.  The view updates diagrams.net
    /// whenever this value changes identity (pointer equality on String is
    /// value-based, so any text change triggers an update).
    @Binding var xmlContent: String

    /// Called when diagrams.net emits a save or autosave event.
    var onSave: ((String) -> Void)?

    // ── NSViewRepresentable ───────────────────────────────────────────────

    func makeCoordinator() -> Coordinator {
        Coordinator(xmlContent: xmlContent, onSave: onSave)
    }

    func makeNSView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()

        // Register the JS→Swift message handler through a weak proxy.
        let proxy = WeakMessageHandler(target: context.coordinator)
        config.userContentController.add(proxy, name: "drawioEvents")

        let webView = WKWebView(frame: .zero, configuration: config)
        webView.navigationDelegate = context.coordinator
#if DEBUG
        if #available(macOS 13.3, *) {
            webView.isInspectable = true
        }
#endif
        context.coordinator.webView = webView

        webView.loadHTMLString(Self.bridgeHTML, baseURL: nil)
        return webView
    }

    func updateNSView(_ webView: WKWebView, context: Context) {
        let coordinator = context.coordinator
        // Only push new XML if it actually changed; avoids a re-load loop.
        guard xmlContent != coordinator.loadedXML else { return }
        coordinator.pendingXML = xmlContent
        if coordinator.isEditorReady {
            coordinator.flushPendingXML()
        }
    }

    // MARK: - Coordinator

    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {

        var onSave: ((String) -> Void)?

        /// XML that is currently displayed by diagrams.net.
        var loadedXML: String

        /// XML waiting to be sent once the editor signals readiness.
        var pendingXML: String?

        /// True once diagrams.net fires its first `init` event.
        var isEditorReady = false

        weak var webView: WKWebView?

        init(xmlContent: String, onSave: ((String) -> Void)?) {
            self.loadedXML = xmlContent
            self.onSave = onSave
        }

        // ── WKScriptMessageHandler ────────────────────────────────────────

        func userContentController(
            _ userContentController: WKUserContentController,
            didReceive message: WKScriptMessage
        ) {
            guard
                message.name == "drawioEvents",
                let body = message.body as? String,
                let data = body.data(using: .utf8),
                let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                let event = json["event"] as? String
            else { return }

            switch event {
            case "init":
                isEditorReady = true
                flushPendingXML()

            case "save", "autosave":
                if let xml = json["xml"] as? String {
                    loadedXML = xml
                    DispatchQueue.main.async { [weak self] in
                        self?.onSave?(xml)
                    }
                }

            case "export":
                // Export responses are handled by a separate closure-based
                // path (future: DrawioToolbar Export button).
                break

            default:
                break
            }
        }

        // ── WKNavigationDelegate ──────────────────────────────────────────

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            // The bridge HTML finished loading.  diagrams.net itself fires
            // `init` once the iframe is ready — we wait for that event.
        }

        // ── Helpers ───────────────────────────────────────────────────────

        /// Send any queued XML to diagrams.net.
        func flushPendingXML() {
            guard let xml = pendingXML else { return }
            pendingXML = nil
            loadedXML = xml
            guard
                let jsonData = try? JSONEncoder().encode(xml),
                let jsonString = String(data: jsonData, encoding: .utf8)
            else { return }
            webView?.evaluateJavaScript("loadXML(\(jsonString));", completionHandler: nil)
        }
    }

    // MARK: - Bridge HTML

    /// Self-contained HTML page that hosts the diagrams.net iframe and
    /// relays all postMessage traffic to/from Swift.
    static let bridgeHTML: String = {
        // swiftlint:disable indentation_width
        return """
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            html, body { width: 100%; height: 100%; overflow: hidden; }
            iframe { width: 100%; height: 100%; border: none; display: block; }
            #error-panel {
              display: none;
              position: absolute; inset: 0;
              align-items: center; justify-content: center;
              background: #f8f8f8;
              font-family: -apple-system, sans-serif;
              font-size: 13px; color: #555;
              text-align: center; padding: 24px;
            }
            #error-panel.visible { display: flex; flex-direction: column; gap: 8px; }
          </style>
        </head>
        <body>
          <iframe id="drawio"
            src="https://embed.diagrams.net/?embed=1&proto=json&spin=1&noExitBtn=1&pages=1&saveAndExit=0&noSaveBtn=0"
            allow="clipboard-read; clipboard-write">
          </iframe>
          <div id="error-panel">
            <strong>Could not load diagrams.net</strong>
            <span>Check your internet connection and try again.</span>
          </div>
          <script>
            var iframe = document.getElementById('drawio');
            var errorPanel = document.getElementById('error-panel');
            var isReady = false;

            // Show error panel if init never fires within 15 seconds.
            var timeout = setTimeout(function() {
              if (!isReady) {
                iframe.style.display = 'none';
                errorPanel.classList.add('visible');
              }
            }, 15000);

            // diagrams.net → Swift bridge
            window.addEventListener('message', function(evt) {
              try {
                var data = (typeof evt.data === 'string') ? JSON.parse(evt.data) : evt.data;
                if (data && data.event) {
                  if (data.event === 'init') {
                    isReady = true;
                    clearTimeout(timeout);
                  }
                  // Forward to Swift.
                  window.webkit.messageHandlers.drawioEvents.postMessage(
                    JSON.stringify(data)
                  );
                }
              } catch (e) { /* ignore malformed messages */ }
            });

            // Swift → diagrams.net: load XML content.
            function loadXML(xml) {
              iframe.contentWindow.postMessage(
                JSON.stringify({ action: 'load', xml: xml }),
                '*'
              );
            }

            // Swift → diagrams.net: request an export.
            function requestExport(format) {
              iframe.contentWindow.postMessage(
                JSON.stringify({ action: 'export', format: format }),
                '*'
              );
            }
          </script>
        </body>
        </html>
        """
        // swiftlint:enable indentation_width
    }()
}

// MARK: - WeakMessageHandler

/// Breaks the retain cycle: WKUserContentController → handler → coordinator.
/// WKWebView → Coordinator: weak; WKUserContentController strongly retains
/// this proxy, but the proxy only weakly holds the real coordinator.
private final class WeakMessageHandler: NSObject, WKScriptMessageHandler {

    weak var target: (NSObject & WKScriptMessageHandler)?

    init(target: NSObject & WKScriptMessageHandler) {
        self.target = target
    }

    func userContentController(
        _ userContentController: WKUserContentController,
        didReceive message: WKScriptMessage
    ) {
        target?.userContentController(userContentController, didReceive: message)
    }
}
