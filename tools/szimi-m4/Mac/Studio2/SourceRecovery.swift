import Foundation
import CryptoKit
import SwiftUI

// Matches only an import for this exact ordered set, submitted after the saved
// boundary. Old jobs for the same SD filenames must not swallow a new take.
struct SourceRecovery: Equatable {
    let draft: SourceDraft
    private let keys: [String]
    let signature: String
    private(set) var remaining: [String]
    private static func digest(_ text: String) -> String {
        SHA256.hash(data: Data(text.utf8)).map { String(format:"%02x",$0) }.joined()
    }
    init(_ draft: SourceDraft) {
        self.draft = draft
        let paths = draft.paths.map { Self.digest(draft.projectID + "\0" + $0.precomposedStringWithCanonicalMapping) }
        keys = paths
        signature = Self.digest(paths.joined(separator:"\n"))
        remaining = draft.paths
    }
    func selectedCount(in basket:SourceSelection)->Int {
        let selected=Set(basket.waiting.map(\.id))
        return remaining.lazy.filter{selected.contains(SourceMaterial.localKey($0))}.count
    }
    mutating func reconcile(_ project: Project) -> Set<String> {
        guard project.id == draft.projectID else {return []}
        let imports = project.jobs.filter { $0.kind == "import" }
        var start = 0
        if let prior = draft.previousImportID {
            guard let idx = imports.lastIndex(where: {$0.id == prior}) else {return []}
            start = idx + 1
        }
        guard let job = imports.dropFirst(start).first(where: {$0.selectionHash == signature}),
              let receipts = job.importedInputs else {return []}
        let local = Set(project.assets.filter(\.verified).map(\.id))
        let completed = Set(zip(draft.paths,keys).compactMap { path, key -> String? in
            guard let asset = receipts[key], local.contains(asset) else {return nil}
            return path
        })
        remaining = draft.paths.filter {!completed.contains($0)}
        return completed
    }

    // Only re-read explicitly requested individual files, never a new directory
    // placed where a file used to be. A restored list still needs user approval.
    func inspect() -> [SourceMaterial] {
        let urls = remaining.compactMap { path -> URL? in
            guard !Task.isCancelled, path.hasPrefix("/"), !path.hasPrefix("//") else {return nil}
            let url = URL(fileURLWithPath:path,isDirectory:false)
            guard MediaFilter.category(url.lastPathComponent) != nil,
                  SourceMaterial.localKey(url.standardizedFileURL.path) == SourceMaterial.localKey(path),
                  SourceMaterial.localKey(url.resolvingSymlinksInPath().path) == SourceMaterial.localKey(path),
                  let info = try? url.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey,.isHiddenKey,
                                                               .volumeIsLocalKey,.isUbiquitousItemKey]),
                  info.isRegularFile == true, info.isSymbolicLink == false, info.isHidden != true,
                  info.volumeIsLocal == true, info.isUbiquitousItem != true else {return nil}
            return url
        }
        return SourceMaterial.pendingItems(urls)
    }
}

struct SourceRecoveryNotice: View {
    @ObservedObject var model: StudioModel
    var body: some View {
        if let recovery=model.sourceRecovery, !model.isWorking, !recovery.remaining.isEmpty {
            let count = recovery.selectedCount(in:model.basket)
            let loaded = count==recovery.remaining.count
            HStack(spacing:12) {
                Image(systemName:"arrow.clockwise.circle").foregroundStyle(StudioPalette.rose).font(.title2)
                VStack(alignment:.leading,spacing:3) {
                    Text("Félbemaradt import · \(count)/\(recovery.remaining.count) hátralévő fájl kijelölve").font(.headline)
                    Text(loaded ? "A már átmásolt fájlok megmaradtak. Ellenőrizd a kijelölést az újrapróbálás előtt." :
                         "A visszaállítás újra kijelöli a hátralévő fájlokat. A forrás legyen csatlakoztatva.").font(.callout)
                }
                Spacer()
                // The pinned footer already offers this action unless the user
                // has started choosing a different set of media.
                if model.stage == .sources && !loaded && (!model.selections.isEmpty || model.needsSourceCopy) {
                    Button("Kijelölés visszaállítása"){model.recoverSelection()}
                        .disabled(model.scanningFiles).accessibilityIdentifier("source-restore-more")
                }
                Button("Emlékeztető elrejtése"){model.finishSourceRecovery()}
                    .disabled(model.scanningFiles).buttonStyle(.borderless)
                    .help("A folytatáshoz mentett fájllistát alaphelyzetbe állítja. A fájlok és a kijelölés megmaradnak.")
            }.padding(12).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
        }
    }
}
