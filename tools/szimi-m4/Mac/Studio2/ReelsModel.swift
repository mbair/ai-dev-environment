import AppKit
import AVKit
import Combine
import Foundation

struct ReelSource: Identifiable {
    let root: URL, projects: URL, legacyCut: LegacyCut?
    let project: String, version: Int, title: String, position: Int, duration: Double
    var volume:Double=1
    let id = UUID()
}
struct ReelCue: Decodable, Identifiable {
    let startMs: Int, endMs: Int, text: String
    var id: Int { startMs }
}
struct ReelClip: Codable, Equatable, Identifiable {
    var id = UUID().uuidString.lowercased().replacingOccurrences(of:"-",with:"")
    var title: String, caption: String, reason: String, startMs: Int, endMs: Int
    var layout = "fit", burn = true, archived = false
    var length: Int { endMs-startMs }
    var textIssue:String? {
        if title.contains("\0") || caption.contains("\0") {return "A beillesztett szöveg érvénytelen karaktert tartalmaz."}
        if title.unicodeScalars.count>150 {return "Túl hosszú a cím. Rövidítsd le 150 karakterre."}
        if caption.unicodeScalars.count>2200 {return "Rövidítsd le a kísérőszöveget 2200 karakterre."}
        return nil
    }
    // Same fields as signature() in reels.py. Archiving does not change the video.
    func matches(_ saved:ReelClip)->Bool {
        id==saved.id && startMs==saved.startMs && endMs==saved.endMs &&
        layout==saved.layout && burn==saved.burn && title.utf8.elementsEqual(saved.title.utf8) &&
        caption.utf8.elementsEqual(saved.caption.utf8)
    }
    static func clock(_ ms: Int) -> String {
        String(format:"%02d:%02d,%03d",ms/60000,(ms/1000)%60,ms%1000)
    }
    var shortLength: String { String(format:"%.1f", Double(length)/1000).replacingOccurrences(of:".",with:",")+" mp" }
}
struct ReelOutput: Decodable, Identifiable {
    let id: String, path: String, created: String, encoder: String, seconds: Double
    let current: Bool, clip: ReelClip
}
struct ReelLibrary: Decodable {
    let movie: String, folder: String, library: String, identity: String
    let generation: Int, durationMs: Int, technical: Bool, skipped: Int
    let clips: [ReelClip], cues: [ReelCue], exports: [ReelOutput]
}
private struct ReelFailure: Error, LocalizedError, Decodable {
    let error: String
    var errorDescription: String? { error }
}

enum ReelWorker {
    static func call(_ action:String, source:ReelSource, library:ReelLibrary?, clips:[ReelClip], selected:String,
                     progress:@escaping @Sendable (Int)->Void) throws -> ReelLibrary {
        var request:[String:Any]=["action":action,"project":source.project,"version":source.version,
                                  "legacy":source.legacyCut != nil,"selected":selected]
        if let library {
            request["identity"]=library.identity
            request["generation"]=library.generation
            request["clips"]=try JSONSerialization.jsonObject(with:JSONEncoder().encode(clips))
        } else if let cut=source.legacyCut {
            if let raw=try? cut.metadataStore.load().text {
                request["chapters"]=PublishMetadata(raw).chapters.map { [$0.seconds*1000,$0.title] as [Any] }
            }
            if let scenes=ReviewMark.legacy(project:cut.project, version:cut.id, duration:source.duration).0 {
                var blocked=[[Int]](), start:Int?
                for (i,f) in scenes.frames.enumerated() {
                    if f<0 && start==nil { start=i }
                    if let begin=start, f>=0 || i==scenes.frames.count-1 {
                        blocked.append([begin*1000/30,((f<0 ? i+1:i)*1000+29)/30]);start=nil
                    }
                }
                request["blocked"]=blocked
            }
        }
        let bytes=try JSONSerialization.data(withJSONObject:request)
        let task=Process(), input=Pipe(), out=Pipe(), status=Pipe()
        task.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
        task.arguments=["-i",source.root.appendingPathComponent(".hang/bin/python").path,"-B",
                        source.root.appendingPathComponent("Mac/Studio2/reels.py").path,source.projects.path]
        task.currentDirectoryURL=source.root
        task.standardInput=input; task.standardOutput=out; task.standardError=status
        status.fileHandleForReading.readabilityHandler={ handle in
            let data=handle.availableData
            if data.isEmpty {handle.readabilityHandler=nil;return}
            if let line=String(decoding:data,as:UTF8.self).split(separator:"\n").last,let n=Int(line),(0...99).contains(n) {progress(n)}
        }
        defer {status.fileHandleForReading.readabilityHandler=nil}
        try task.run()
        do {try input.fileHandleForWriting.write(contentsOf:bytes);try input.fileHandleForWriting.close()}
        catch {try? input.fileHandleForWriting.close();throw error}
        let result=out.fileHandleForReading.readDataToEndOfFile()
        task.waitUntilExit()
        if let issue=try? JSONDecoder().decode(ReelFailure.self,from:result){throw issue}
        guard task.terminationStatus==0, let response=try? JSONDecoder().decode(ReelLibrary.self,from:result)
        else {throw ReelFailure(error:"A helyi feldolgozó nem válaszolt. Ellenőrizd a tárhelyet és próbáld újra.")}
        return response
    }
}

@MainActor final class ReelsModel: ObservableObject {
    let source: ReelSource
    let player=AVPlayer()
    @Published var library: ReelLibrary?
    @Published var clips=[ReelClip]()
    @Published var selected=""
    @Published var section=0
    @Published var output:ReelOutput?
    @Published var busy=false
    @Published var playing=false
    @Published var position=0
    @Published var progress=0
    @Published var message=""
    @Published var error=""
    @Published var operation=""
    @Published var backdrop:NSImage?
    @Published var showTranscript=false
    @Published var discardPrompt=false
    private var tracker:Any?, backgroundTask:Task<Void,Never>?
    private var sequence=UUID()
    private var observations=Set<AnyCancellable>()
    @Published private(set) var missing=Set<String>()
    init(source:ReelSource){self.source=source;player.volume=Float(source.volume)}
    var available:[ReelOutput] { (library?.exports ?? []).filter{!missing.contains($0.id)} }
    func isCurrent(_ row:ReelOutput)->Bool {clips.contains{$0.matches(row.clip)}}
    var invalidDraft:ReelClip? {clips.first{$0.textIssue != nil}}
    func showDraft(_ c:ReelClip) {
        section=c.archived ? 2:0
        select(c)
    }
    var index:Int? {clips.firstIndex{$0.id==selected}}
    var clip:ReelClip? {index.map{clips[$0]}}
    var changed:Bool {library.map{$0.clips != clips} ?? false}
    var current:ReelOutput? {
        guard let c=clip else{return nil}
        return available.first{c.matches($0.clip)}
    }
    var activeCue:String {
        guard output==nil,clip?.burn==true else{return ""}
        return library?.cues.first{$0.startMs<=position && position<$0.endMs}?.text ?? ""
    }
    var interval:ClosedRange<Int> {
        if let output{return 0...max(1,output.clip.length)}
        if let c=clip{return c.startMs...c.endMs}
        return 0...1
    }
    var valid:Bool {
        guard let c=clip,let l=library else{return false}
        return !c.title.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty && !c.archived &&
            l.cues.contains{$0.startMs<c.endMs && $0.endMs>c.startMs}
    }
    var issue:String? {
        guard let c=clip,let l=library else{return nil}
        if c.title.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty {return "Adj címet a részletnek."}
        if let issue=c.textIssue {return issue}
        if !l.cues.contains(where:{$0.startMs<c.endMs && $0.endMs>c.startMs}) {return "A vágásba kerüljön legalább egy feliratos mondat."}
        return nil
    }
    func perform(_ action:String, then:(()->Void)?=nil) {
        guard !busy else{return}
        if action != "load",let invalid=invalidDraft {
            if invalid.id != selected || output != nil {showDraft(invalid)}
            error="Javítsd a jelzett szöveget a mentés előtt."
            return
        }
        pause()
        let run=UUID()
        sequence=run; busy=true; operation=action; progress=0; error="";message=""
        let args=(source,library,clips,selected)
        let feedback: @Sendable (Int)->Void = { [weak self] value in
            Task { @MainActor in
                if let self,self.sequence==run,self.busy {self.progress=max(value,self.progress)}
            }
        }
        Task {
            do {
                let data=try await Task.detached(priority:.userInitiated){
                    try ReelWorker.call(action,source:args.0,library:args.1,clips:args.2,selected:args.3,progress:feedback)
                }.value
                guard run==sequence else{return}
                library=data; clips=data.clips;missing.removeAll()
                busy=false
                if action=="load" {
                    if let first=clips.first(where:{!$0.archived}) { select(first) }
                    else if !clips.isEmpty { changeSection(2) }
                    else { message="Nincs biztos javaslat. A + gombbal választhatsz saját részletet." }
                } else if action=="export",let newest=current {
                    message="Elkészült a videó, a magyar felirat és a szöveg."
                    section=1;inspect(newest,resume:false)
                } else {message="A részleteket elmentettem."}
                then?()
            } catch {
                guard run==sequence else{return}
                busy=false;self.error=error.localizedDescription
            }
        }
    }
    func changeSection(_ next:Int) {
        section=next
        if next==1 {
            let rows=available
            if let row=rows.first(where:{$0.clip.id==selected && isCurrent($0)}) ??
                       rows.first(where:{$0.clip.id==selected}) ?? rows.first {
                inspect(row)
                return
            }
        } else if let c=clips.first(where:{$0.id==selected && $0.archived==(next==2)}) ??
                        clips.first(where:{$0.archived==(next==2)}) {
            select(c)
            return
        }
        stop(); output=nil;selected=""
    }
    // Draft time is absolute. MP4 time is relative to the exported cut.
    private func sourceTime(for id:String)->Int? {
        guard id==selected else{return nil}
        return position+(output?.clip.startMs ?? 0)
    }
    func select(_ c:ReelClip) {
        guard let lib=library else{return}
        let at=sourceTime(for:c.id) ?? c.startMs
        output=nil;selected=c.id
        open(URL(fileURLWithPath:lib.movie),start:c.startMs,end:c.endMs,background:true,anchor:at)
    }
    func inspect(_ row:ReelOutput,resume:Bool=true) {
        guard FileManager.default.fileExists(atPath:row.path) else {
            missing.insert(row.id)
            if let c=clips.first(where:{$0.id==row.clip.id}) {showDraft(c)}
            else {changeSection(0)}
            error="A videó elkerült a mappából. A vázlatból újra elkészítheted."
            return
        }
        let at=resume ? (sourceTime(for:row.clip.id) ?? row.clip.startMs)-row.clip.startMs:0
        output=row;selected=row.clip.id
        open(URL(fileURLWithPath:row.path),start:0,end:row.clip.length,background:false,anchor:at)
    }
    func add(copy:ReelClip?=nil,at:Int?=nil) {
        guard let l=library,clips.count<200 else{return}
        let anchor=min(max(0,at ?? source.position),l.durationMs-3000)
        let cue=l.cues.first{$0.endMs>anchor} ?? l.cues.last
        let a=min(cue?.startMs ?? anchor,l.durationMs-3000)
        let last=min(a+30000,l.durationMs)
        let b=l.cues.last(where:{$0.endMs<=last && $0.endMs>=a+3000})?.endMs ?? last
        var item=copy ?? ReelClip(title:"Saját részlet",caption:cue?.text ?? "",reason:"Kézi kijelölés",startMs:a,endMs:b)
        if copy != nil {
            item.id=UUID().uuidString.lowercased().replacingOccurrences(of:"-",with:"")
            item.title=String(item.title.prefix(135))+" · másolat"
            item.archived=false
        }
        clips.insert(item,at:0);section=0;select(item);message="A részletet szabadon szerkesztheted."
    }
    func toggleArchive() {
        guard let i=index else{return}
        if !clips[i].archived,let invalid=invalidDraft {
            showDraft(invalid);error="Archiválás előtt javítsd a szöveget."
            return
        }
        clips[i].archived.toggle()
        let c=clips[i]
        changeSection(section)
        if !c.archived { section=0;select(c) }
        perform("save")
    }
    var cutSentence:Bool {
        guard let c=clip,let l=library else{return false}
        return l.cues.contains{ ($0.startMs<c.startMs && c.startMs<$0.endMs) ||
                                ($0.startMs<c.endMs && c.endMs<$0.endMs) }
    }
    var wholeSentence:ClosedRange<Int>? {
        guard let c=clip,let l=library,cutSentence else{return nil}
        let a=l.cues.first(where:{$0.endMs>c.startMs}).map{min(c.startMs,$0.startMs)} ?? c.startMs
        let b=l.cues.last(where:{$0.startMs<c.endMs}).map{max(c.endMs,$0.endMs)} ?? c.endMs
        guard b-a<=90000,b<=l.durationMs else{return nil}
        return a...b
    }
    func includeWholeSentence() {
        guard let bounds=wholeSentence else{return}
        trim(start:true,to:bounds.lowerBound)
        trim(start:false,to:bounds.upperBound)
        seek(bounds.lowerBound)
    }
    func trim(start:Bool,to ms:Int) {
        guard let i=index,let l=library else{return}
        pause()
        var c=clips[i]
        if start {c.startMs=min(c.endMs-3000,max(0,c.endMs-90000,ms))}
        else {c.endMs=max(c.startMs+3000,min(l.durationMs,c.startMs+90000,ms))}
        clips[i]=c
        player.currentItem?.forwardPlaybackEndTime=CMTime(value:Int64(c.endMs),timescale:1000)
        seek(start ? c.startMs:max(c.startMs,c.endMs-1500))
    }
    func open(_ url:URL,start:Int,end:Int,background:Bool,anchor:Int) {
        stop()
        let item=AVPlayerItem(url:url)
        player.replaceCurrentItem(with:item)
        item.forwardPlaybackEndTime=CMTime(value:Int64(end),timescale:1000)
        seek(min(max(anchor,start),end-1))
        NotificationCenter.default.publisher(for:.AVPlayerItemDidPlayToEndTime,object:item)
            .receive(on:DispatchQueue.main).sink { [weak self,weak item] _ in
                guard let self,let item,self.player.currentItem===item else{return}
                self.pause()
            }.store(in:&observations)
        item.publisher(for:\.status).receive(on:DispatchQueue.main).sink { [weak self,weak item] state in
            guard let self,let item,self.player.currentItem===item,state == .failed else{return}
            self.pause()
            self.error="A videó nem játszható le. Ellenőrizd a fájlt a Finderben."
        }.store(in:&observations)
        if background {
            backgroundTask=Task { [weak self] in
                let gen=AVAssetImageGenerator(asset:AVURLAsset(url:url))
                gen.appliesPreferredTrackTransform=true;gen.maximumSize=CGSize(width:400,height:400)
                if let frame=try? await gen.image(at:CMTime(value:Int64(start+250),timescale:1000)).image,!Task.isCancelled {
                    self?.backdrop=NSImage(cgImage:frame,size:.zero)
                }
            }
        }
        tracker=player.addPeriodicTimeObserver(forInterval:CMTime(value:1,timescale:10),queue:.main){[weak self,weak item] time in
            Task { @MainActor in
                guard let self,let item,self.player.currentItem===item,time.seconds.isFinite else{return}
                let range=self.interval
                let ms=Int((time.seconds*1000).rounded())
                self.position=min(max(range.lowerBound,ms),range.upperBound)
                if ms>=range.upperBound-10 || (self.playing && self.player.timeControlStatus == .paused && ms>range.upperBound-150) {self.pause()}
            }
        }
    }
    func pause(){player.pause();playing=false}
    func seek(_ ms:Int) {
        position=min(max(ms,interval.lowerBound),interval.upperBound)
        player.seek(to:CMTime(value:Int64(position),timescale:1000),toleranceBefore:.zero,toleranceAfter:.zero)
    }
    func play(){
        if playing {pause();return}
        if position>=interval.upperBound-150 {seek(interval.lowerBound)}
        player.play();playing=true
    }
    func stop(){
        pause();observations.removeAll();backgroundTask?.cancel();backdrop=nil
        if let tracker {player.removeTimeObserver(tracker);self.tracker=nil}
        player.replaceCurrentItem(with:nil)
    }
}
