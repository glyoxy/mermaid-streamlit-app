# diagrams.net Integration

MermaidPad embeds the [diagrams.net](https://www.diagrams.net/) editor as a
second document type alongside the Mermaid editor.  The two editors are
completely independent: opening a `.mermaid` file uses `MainSplitView`; opening
a `.drawio` file uses `DrawioContentView`.

---

## File type

| Property | Value |
|---|---|
| Extension | `.drawio` |
| UTType identifier | `com.mermaidpad.drawio-diagram` |
| Conforms to | `public.xml` |
| MIME type | `application/vnd.jgraph.mxfile` |
| Format | mxGraph XML |

The UTType is **exported** by MermaidPad (declared in `Info.plist` and
`project.yml`) so macOS associates `.drawio` files with the app even before the
user opens one manually.

---

## Architecture

```
MermaidPadApp
└── DocumentGroup(DrawioDocument)
    └── DrawioContentView          ← SwiftUI host
        ├── DrawioToolbar          ← badge + future export button
        └── DrawioEditorView       ← NSViewRepresentable
            └── WKWebView
                └── bridge.html    ← local HTML page
                    └── <iframe src="embed.diagrams.net">
```

### Communication layers

```
diagrams.net iframe
      │  window.postMessage (JSON)
      ▼
bridge.html (JS)
      │  window.webkit.messageHandlers.drawioEvents.postMessage(JSON string)
      ▼
WeakMessageHandler  ──weak──►  Coordinator (WKScriptMessageHandler)
                                      │  evaluateJavaScript("loadXML(...)")
                                      ▼
                               DrawioDocument.xmlContent
                               (SwiftUI marks document dirty → native ⌘S)
```

---

## embed.diagrams.net protocol

diagrams.net uses a postMessage protocol when embedded via
`https://embed.diagrams.net/?embed=1&proto=json`.

### Events received from diagrams.net (JS → Swift)

| `event` field | Payload | Action |
|---|---|---|
| `init` | — | Editor is ready; flush queued XML |
| `save` | `xml: string` | Persist XML; mark document dirty |
| `autosave` | `xml: string` | Same as save |
| `export` | `data: string`, `format: string` | Pass to export callback (Slice 4) |

### Actions sent to diagrams.net (Swift → JS)

| JS function | Arguments | Effect |
|---|---|---|
| `loadXML(xml)` | `xml: string` | Replace diagram with given mxGraph XML |
| `requestExport(format)` | `format: "svg" \| "png" \| "pdf"` | Triggers `export` event |

### iframe URL parameters

| Parameter | Value | Purpose |
|---|---|---|
| `embed` | `1` | Enable embed mode |
| `proto` | `json` | Use JSON postMessage protocol |
| `spin` | `1` | Show loading spinner |
| `noExitBtn` | `1` | Hide the exit/close button |
| `pages` | `1` | Enable multi-page diagrams |
| `saveAndExit` | `0` | Hide "Save and Exit" button |
| `noSaveBtn` | `0` | Keep the Save button visible |

---

## Save / load flow

### Opening a file

1. macOS passes the `.drawio` file to `DrawioDocument.init(configuration:)`.
2. The raw UTF-8 XML is stored in `DrawioDocument.xmlContent`.
3. SwiftUI binds `xmlContent` to `DrawioEditorView`.
4. `DrawioEditorView.makeNSView` loads the bridge HTML.
5. When the bridge receives the `init` event from diagrams.net, it calls
   `flushPendingXML()` which evaluates `loadXML(<json-encoded-xml>)` in the
   WKWebView.
6. `loadXML` posts `{ action: "load", xml }` to the diagrams.net iframe.

### Editing and saving

1. The user edits the diagram inside diagrams.net.
2. Clicking Save (or autosave) causes diagrams.net to post a `save`/`autosave`
   event with updated mxGraph XML.
3. `Coordinator.userContentController(_:didReceive:)` parses the event and
   calls `onSave(xml)`.
4. `DrawioContentView` writes the new XML to `document.xmlContent` via the
   `onSave` closure.
5. SwiftUI's `@Binding` marks the document as modified; the macOS title bar
   shows the unsaved-changes dot.
6. ⌘S / File ▶ Save invokes `DrawioDocument.fileWrapper(configuration:)`,
   which encodes `xmlContent` as UTF-8 and writes it to disk.

### Preventing re-load loops

`Coordinator.loadedXML` tracks the XML last sent to diagrams.net.
`DrawioEditorView.updateNSView` compares the new binding value against
`loadedXML` and skips the `loadXML` call when they are identical, preventing an
infinite save→update→reload cycle.

---

## Retain-cycle prevention

`WKUserContentController` strongly retains every registered
`WKScriptMessageHandler`.  If the `Coordinator` were registered directly, the
cycle would be:

```
WKWebView → WKWebViewConfiguration → WKUserContentController
    → Coordinator → WKWebView (weak)   ← cycle broken here
```

The `WeakMessageHandler` wrapper holds only a `weak var target: Coordinator?`,
so the `WKUserContentController` retains the proxy but not the coordinator.
The coordinator is owned by the SwiftUI view tree and is released normally when
the window closes.

---

## Limitations (v1)

- **Network required.** The diagrams.net editor is loaded from
  `embed.diagrams.net`.  There is no offline fallback.
- **No Mermaid ↔ diagrams.net conversion.** The two editors are independent.
  There is no automated round-trip between `.mermaid` and `.drawio` formats.
- **Export stub.** The Export toolbar button is disabled (Slice 4).
- **No iCloud / sandbox.** Document access is unrestricted in v1.
- **Single window per document.** macOS `DocumentGroup` behaviour; multiple
  windows for the same file are not explicitly prevented but may show stale
  content in the second window.

---

## Future improvements (Slice 4+)

- Export as SVG / PNG / PDF via `requestExport(format:)`.
- Offline fallback: bundle a local copy of the diagrams.net editor.
- Keyboard shortcut for Save in the diagrams.net toolbar.
- Drag-and-drop `.drawio` files onto the Mermaid editor window to open a
  separate diagrams.net window.
