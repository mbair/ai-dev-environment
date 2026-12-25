import Foundation

struct SourceMaterial: Identifiable, Equatable, Sendable {
    let url: URL
    let name: String
    let section: String
    let bytes: Int64?
    let pending: Bool
    // Finder and Foundation may spell the same local temporary path in
    // either form. Normalize only the two macOS aliases, not user symlinks.
    static func localKey(_ path:String)->String {
        path.hasPrefix("/var/") || path.hasPrefix("/tmp/") ? "/private"+path:path
    }
    var id: String {Self.localKey(url.standardizedFileURL.path)}
    var isVideo: Bool {MediaFilter.category(name) == "video"}
    var usable: Bool {(bytes ?? 0) > 0 && MediaFilter.category(name) != nil}
    static func pendingItems(_ files:[URL])->[SourceMaterial] {
        files.compactMap { u in
            guard u.isFileURL, let kind=MediaFilter.category(u.lastPathComponent),
                  let info=try? u.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey,.isSymbolicLinkKey]),
                  info.isRegularFile==true,info.isSymbolicLink==false,let count=info.fileSize,count>0 else{return nil}
            return SourceMaterial(url:u,name:u.lastPathComponent,
                                  section:kind=="video" ? "Új videók":"Új képek",bytes:Int64(count),pending:true)
        }
    }
}

// A selection is a draft. Only an explicit import can change a project.
// Omitted items stay visible and can be restored individually or all at once.
struct SourceSelection: Equatable {
    private struct Choices: Equatable {
        var additions=[SourceMaterial]()
        var omitted=Set<String>()
    }
    private var originals=[SourceMaterial]()
    private var choices=Choices()
    private var history=[Choices]()
    var items:[SourceMaterial] {choices.additions+originals}
    var selected:[SourceMaterial] {items.filter(includes)}
    var waiting:[SourceMaterial] {selected.filter(\.pending)}
    var changesExisting:Bool {originals.contains{$0.usable && choices.omitted.contains($0.id)}}
    var edited:Bool {changesExisting || !waiting.isEmpty}
    var canReset:Bool {choices != Choices()}
    var canUndo:Bool {!history.isEmpty}
    var videoCount:Int {selected.filter(\.isVideo).count}
    var size:Int64 {selected.reduce(0){min(Int64.max-$0, $1.bytes ?? 0)+$0}}
    func includes(_ item:SourceMaterial)->Bool {item.usable && !choices.omitted.contains(item.id)}
    func visible(_ filter:String,_ search:String)->[SourceMaterial] {
        let q=search.trimmingCharacters(in:.whitespacesAndNewlines)
        return items.filter { item in
            guard q.isEmpty || item.name.localizedStandardContains(q) || item.section.localizedStandardContains(q) else{return false}
            switch filter {
            case "video":return item.isVideo
            case "photo":return !item.isVideo
            case "omitted":return !includes(item)
            default:return true
            }
        }
    }
    mutating func updateOriginals(_ files:[SourceMaterial]){
        var ids=Set<String>()
        let next=files.filter{!$0.pending && ids.insert($0.id).inserted}
        guard originals != next else{return}
        originals=next
        choices.additions.removeAll{ids.contains($0.id)}
        choices.omitted.formIntersection(Set(items.map(\.id)))
        history=[]
    }
    private mutating func update(_ next:Choices) {
        guard next != choices else{return}
        if history.count>=24 {history.removeFirst()}
        history.append(choices)
        choices=next
    }
    mutating func add(_ files:[SourceMaterial]) {
        var ids=Set(items.map(\.id)), next=choices
        for file in files where file.pending && file.usable {
            if ids.insert(file.id).inserted {next.additions.append(file)}
            next.omitted.remove(file.id)
        }
        update(next)
    }
    mutating func toggle(_ files:[SourceMaterial]) {
        let known=Set(items.filter(\.usable).map(\.id))
        let targets=known.intersection(files.map(\.id))
        var next=choices
        if targets.isDisjoint(with:choices.omitted) {next.omitted.formUnion(targets)}
        else {next.omitted.subtract(targets)}
        update(next)
    }
    mutating func undo() {if let old=history.popLast(){choices=old}}
    mutating func reset() {update(Choices())}
    // An individually verified source now lives at the worker's content-addressed URL.
    // Undo must not reintroduce the old path as a second, pending item.
    mutating func acknowledge(_ paths:Set<String>) {
        guard !paths.isEmpty else {return}
        let old=choices.additions.count
        choices.additions.removeAll{paths.contains($0.url.path)}
        if old != choices.additions.count {
            choices.omitted.formIntersection(Set(items.map(\.id)))
            history=[]
        }
    }
    mutating func imported(){choices=Choices();history=[]}
}
