import AppKit
import AVKit
import Combine
import Foundation

struct ReelSource: Identifiable {
    let root: URL, projects: URL, legacyCut: LegacyCut?
    let project: String, version: Int, title: String, position: Int, duration: Double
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
    init(source:ReelSource){self.source=source}
    var index:Int? {clips.firstIndex{$0.id==selected}}
    var clip:ReelClip? {index.map{clips[$0]}}
    var changed:Bool {library.map{$0.clips != clips} ?? false}
    var current:ReelOutput? {
        guard let c=clip else{return nil}
        return library?.exports.first{ row in
            var saved=row.clip;saved.archived=c.archived
            return saved==c
        }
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
        if c.title.unicodeScalars.count>150 || c.caption.unicodeScalars.count>2200 {return "Legfeljebb 150 karakteres cím és 2200 karakteres szöveg menthető."}
        if !l.cues.contains(where:{$0.startMs<c.endMs && $0.endMs>c.startMs}) {return "A vágásba kerüljön legalább egy feliratos mondat."}
        return nil
    }
    func perform(_ action:String, then:(()->Void)?=nil) {
        guard !busy else{return}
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
                library=data; clips=data.clips
                busy=false
                if action=="load" {
                    if let first=clips.first(where:{!$0.archived}) { select(first) }
                    else if !clips.isEmpty { changeSection(2) }
                    else { message="Nincs biztos javaslat. A + gombbal választhatsz saját részletet." }
                } else if action=="export",let newest=current {
                    message="Elkészült a videó, a magyar felirat és a szöveg."
                    section=1;inspect(newest)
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
        if next==1,let row=library?.exports.first {inspect(row);return}
        if next != 1,let c=clips.first(where:{$0.archived==(next==2)}) {select(c);return}
        stop(); output=nil;selected=""
    }
    func select(_ c:ReelClip) {
        guard let lib=library else{return}
        output=nil;selected=c.id
        open(URL(fileURLWithPath:lib.movie),start:c.startMs,end:c.endMs,background:true)
    }
    func inspect(_ row:ReelOutput) {
        guard FileManager.default.fileExists(atPath:row.path) else{stop();output=nil;error="A fájl már nincs a helyén. Nyisd meg újra a Reelst.";return}
        output=row;selected=row.clip.id
        open(URL(fileURLWithPath:row.path),start:0,end:row.clip.length,background:false)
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
        clips[i].archived.toggle()
        let c=clips[i]
        changeSection(section)
        if !c.archived { section=0;select(c) }
        perform("save")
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
    func open(_ url:URL,start:Int,end:Int,background:Bool) {
        stop()
        let item=AVPlayerItem(url:url)
        player.replaceCurrentItem(with:item)
        item.forwardPlaybackEndTime=CMTime(value:Int64(end),timescale:1000)
        seek(start)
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
        pause();backgroundTask?.cancel();backdrop=nil
        if let tracker {player.removeTimeObserver(tracker);self.tracker=nil}
        player.replaceCurrentItem(with:nil)
    }
}
