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
        let measured=await SourceDurationSummary.measure([a,b,c],decoder:URL(fileURLWithPath:fm.currentDirectoryPath).appendingPathComponent(".local/bin/ffmpeg"))
        precondition(measured?.complete==true && measured?.label=="0:06")
        let originals=try [a,b,c].map{try Data(contentsOf:$0)}
        let model=StudioModel()
        try await wait("catalog",model){!model.legacyProjects.isEmpty}
        precondition(model.preferences.autoPrepare==false)
        model.openLegacy(model.legacyProjects[0])
        let originalKey=model.sourceKey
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
        // The second addition is intentionally an unreadable PNG. It passes
        // space estimation, then fails decoding after the good clip is committed.
        let bad=sandbox.appendingPathComponent("blokk-április.png")
        try Data("invalid test image".utf8).write(to:bad,options:.withoutOverwriting)
        model.addSources([b,bad])
        try await wait("add second batch",model){!model.scanningFiles}
        precondition(model.selections.count==2)
        let projectID=model.project!.id
        model.importSelected()
        for _ in 0..<240 {
            if !model.isWorking && model.currentJob?.status=="failed" {break}
            try await Task.sleep(nanoseconds:50_000_000)
        }
        precondition(model.currentJob?.status=="failed" && !model.isWorking)
        precondition(model.project?.assets.count==2 && model.basket.items.count==3)
        precondition(model.selections.map(\.path)==[bad.path])
        precondition(model.sourceRecovery?.remaining==[bad.path])
        let firstJob=model.project!.jobs.first{$0.kind=="import"}!
        let failed=model.currentJob!
        let stale=SourceDraft(projectID:projectID,paths:[b.path,bad.path],previousImportID:failed.id)
        var staleRecovery=SourceRecovery(stale)
        precondition(staleRecovery.reconcile(model.project!).isEmpty)
        let wrongOrder=SourceDraft(projectID:projectID,paths:[bad.path,b.path],previousImportID:firstJob.id)
        var mismatch=SourceRecovery(wrongOrder)
        precondition(mismatch.reconcile(model.project!).isEmpty)
        let restart=StudioModel()
        try await wait("reopen",restart){restart.projects.contains{$0.id==projectID}}
        restart.openProject(projectID)
        precondition(restart.sourceRecovery?.remaining==[bad.path] && restart.selections.isEmpty)
        precondition(!restart.isWorking && restart.currentJob?.id==failed.id)
        try fm.moveItem(at:bad,to:sandbox.appendingPathComponent("unreadable-fixture.png"))
        restart.recoverSelection()
        try await wait("disconnected",restart){!restart.scanningFiles}
        precondition(restart.selections.isEmpty && restart.scanMessage.contains("hiányzik"))
        precondition(restart.sourceRecovery?.remaining==[bad.path])
        let pixel=Data(base64Encoded:"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")!
        try pixel.write(to:bad,options:.withoutOverwriting)
        restart.recoverSelection()
        try await wait("reconnected",restart){!restart.scanningFiles}
        precondition(restart.selections.map(\.path)==[bad.path] && restart.currentJob?.id==failed.id)
        restart.importSelected()
        try await wait("resume",restart){
            restart.refreshIfNeeded()
            return !restart.isWorking && restart.project?.assets.count==3 && restart.currentJob?.status=="succeeded"
        }
        precondition(restart.selections.isEmpty && restart.sourceRecovery==nil)
        let cleared=try SourceDraftStore(directory:sandbox).load(projectID)
        let preserved=try [a,b,c].map{try Data(contentsOf:$0)}
        precondition(cleared==nil && preserved==originals && restart.currentJob?.importedInputs?.count==1)
        precondition(restart.project?.assets.filter{$0.name=="b.mp4"}.count==1)
        print("Partial import → new model → absent source → explicit recovery OK · only the missing file fetched")
        // An edited project must keep its cut when the user adds a video.
        let state=projects.appendingPathComponent(projectID).appendingPathComponent("state.json")
        let bytes=try Data(contentsOf:state)
        var edited=try JSONSerialization.jsonObject(with:bytes) as! [String:Any]
        edited["activeRevision"]=1
        edited["revisions"]=[["id":1,"duration":2,"renderSeconds":1,"contentApproved":false,"artifacts":[]]] as [[String:Any]]
        let editedProject=try JSONDecoder().decode(Project.self,from:JSONSerialization.data(withJSONObject:edited))
        restart.projects=[editedProject]
        restart.basket.add(SourceMaterial.pendingItems([bad]))
        precondition(restart.activeRevision?.id==1 && !restart.needsSourceCopy)
        restart.basket.add(SourceMaterial.pendingItems([c]))
        precondition(restart.needsSourceCopy)
        restart.importSelected()
        precondition(!restart.busy && restart.activeRevision?.id==1)
        let sameState=try Data(contentsOf:state)
        precondition(sameState==bytes)
        model.openLegacy(folder)
        precondition(model.sourceKey==originalKey && model.basket.changesExisting)
        precondition(model.basket.waiting.map(\.id)==[SourceMaterial.localKey(c.path)])
        print("Parent selection preserved and existing edits protected OK")
    }
}
