import Foundation

@main struct SourceWorkflowTest {
    static let sandbox=FileManager.default.temporaryDirectory
        .appendingPathComponent("studio-selection-"+UUID().uuidString,isDirectory:true)
        .resolvingSymlinksInPath()
    @MainActor static func wait(_ title:String,_ model:StudioModel,_ condition:()->Bool) async throws {
        for _ in 0..<240 {
            if !model.error.isEmpty {throw NSError(domain:model.error,code:1)}
            if condition() {return}
            try await Task.sleep(nanoseconds:50_000_000)
        }
        let detail="Timeout "+title+" · busy=\(model.busy) · worker=\(model.workerBusy) · pending=\(model.selections.count) · selected=\(model.project != nil) · job=\(model.currentJob?.status ?? "-")"
        throw NSError(domain:detail,code:1)
    }
    @MainActor static func main() async throws {
        let fm=FileManager.default
        try fm.createDirectory(at:sandbox,withIntermediateDirectories:false)
        let projects=sandbox.appendingPathComponent("projects")
        let folder=sandbox.appendingPathComponent("fixtures/2001-02-03")
        for dir in [projects,folder.appendingPathComponent("01-Olympus"),folder.appendingPathComponent("04-Elozetes")] {
            try fm.createDirectory(at:dir,withIntermediateDirectories:true)
        }
        var settings=StudioPreferences()
        settings.autoPrepare=false
        try StudioPreferencesStore(directory:sandbox).save(settings)
        let a=folder.appendingPathComponent("01-Olympus/a.mp4")
        let b=folder.appendingPathComponent("01-Olympus/b.mp4")
        let c=sandbox.appendingPathComponent("extra.mp4")
        for (index,target) in [a,b,c].enumerated() {
            try fm.copyItem(at:URL(fileURLWithPath:CommandLine.arguments[index+1]),to:target)
        }
        let originals=try [a,b,c].map{try Data(contentsOf:$0)}
        let model=StudioModel()
        try await wait("catalog",model){!model.legacyProjects.isEmpty}
        precondition(model.preferences.autoPrepare==false)
        model.openLegacy(model.legacyProjects[0])
        let inputs=SourceMaterial.pendingItems([a,b]).map{
            SourceMaterial(url:$0.url,name:$0.name,section:"Olympus",bytes:$0.bytes,pending:false)
        }
        model.showOriginals(inputs)
        precondition(model.basket.videoCount==2)
        model.basket.toggle([inputs[1]])
        model.addSources([c,c])
        try await wait("add",model){!model.scanningFiles}
        precondition(model.basket.videoCount==2 && model.basket.waiting.count==1 && model.basket.changesExisting)
        model.startSelection()
        try await wait("create/import",model) {
            model.refreshIfNeeded()
            return !model.isWorking && model.project?.assets.count==2 && model.currentJob?.status=="succeeded"
        }
        guard let first=model.project else {throw CocoaError(.fileNoSuchFile)}
        precondition(Set(first.assets.map(\.name))==Set(["a.mp4","extra.mp4"]))
        precondition(model.basket.waiting.isEmpty && model.basket.selected.count==2)
        model.basket.toggle(model.basket.items.filter{$0.name=="extra.mp4"})
        model.startSelection()
        try await wait("second selection",model) {
            model.refreshIfNeeded()
            return !model.isWorking && model.project?.assets.count==1 && model.currentJob?.status=="succeeded"
        }
        precondition(model.project?.assets.first?.name=="a.mp4" && model.project?.id != first.id)
        precondition(model.projects.first(where:{$0.id==first.id})?.assets==first.assets)
        let unchanged=try [a,b,c].map{try Data(contentsOf:$0)}
        precondition(unchanged==originals)
        print("StudioModel → dispatch → engine OK · add, omit, two isolated projects and untouched inputs")
    }
}
