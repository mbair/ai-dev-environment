import AppKit
import Combine

// One local job at a time; it does not render or upload a video.
final class ThumbnailJobs:ObservableObject {
 static let shared=ThumbnailJobs()
 static let names=["A-Markahu.jpg","B-Figyelemfelkelto.jpg","C-Kreativ.jpg"]
 @Published private(set) var running:Int?=nil
 @Published private(set) var messages:[Int:String]=[:]
 private var attempted=Set<String>()
 private var stable:[Int:(String,Date)]=[:]
 var enabled:Bool {
  get{UserDefaults.standard.object(forKey:"studio.thumbnail.auto") as? Bool ?? true}
  set{UserDefaults.standard.set(newValue,forKey:"studio.thumbnail.auto");objectWillChange.send()}
 }
 var creative:Bool {
  get{UserDefaults.standard.object(forKey:"studio.thumbnail.creative") as? Bool ?? true}
  set{UserDefaults.standard.set(newValue,forKey:"studio.thumbnail.creative");objectWillChange.send()}
 }
 func base(_ v:Int)->URL{file("YouTube/Automatikus-v\(v)")}
 func candidates(_ v:Int)->[URL]{
  let dirs=(try? fm.contentsOfDirectory(at:base(v),includingPropertiesForKeys:[.isDirectoryKey])) ?? []
  for d in dirs.sorted(by:{$0.lastPathComponent>$1.lastPathComponent}) {
   guard exists(d.appendingPathComponent("manifest.json")) else{continue}
   let files=Self.names.map{d.appendingPathComponent($0)}
   if files.allSatisfy({ExportFiles(v).available($0)}){return files}
  };return []
 }
 func canRepair(_ v:Int)->Bool{
  guard let d=candidates(v).first?.deletingLastPathComponent() else{return false}
  return exists(d.appendingPathComponent("ai-plan.json")) && (0..<3).allSatisfy{exists(d.appendingPathComponent("background-\($0).png"))}
 }
 func repair(_ v:Int){
  guard running==nil,canRepair(v),let src=candidates(v).first?.deletingLastPathComponent(),let cut=Cut.list().first(where:{$0.id==v}) else{return}
  let t=title(v)
  let stamp=String(format:"%020lld",Int64(Date().timeIntervalSince1970*1000))
  let dest=base(v).appendingPathComponent(stamp+"-"+UUID().uuidString)
  let helper=Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/ThumbnailAuto")
  running=v;messages[v]="Jobb portrék keresése • M4 előszűrés és ChatGPT képrangsor…"
  DispatchQueue.global(qos:.utility).async { [self] in
   var message="A portréjavítás nem sikerült; a korábbi képek megmaradtak."
   do {
    try fm.createDirectory(at:dest,withIntermediateDirectories:true)
    for name in ["ai-plan.json"]+(0..<3).flatMap({["background-\($0).png","run-\($0).json"]}){
     try fm.copyItem(at:src.appendingPathComponent(name),to:dest.appendingPathComponent(name))
    }
    func run(_ args:[String])throws{
     let p=Process(),pipe=Pipe();p.executableURL=helper;p.arguments=args;p.standardOutput=pipe;p.standardError=pipe;p.currentDirectoryURL=root
     try p.run();let raw=String(decoding:pipe.fileHandleForReading.readDataToEndOfFile(),as:UTF8.self);p.waitUntilExit()
     if p.terminationStatus != 0 {throw NSError(domain:"Portré",code:Int(p.terminationStatus),userInfo:[NSLocalizedDescriptionKey:raw.split(whereSeparator:\.isNewline).last.map(String.init) ?? "Hiba"])}
    }
    try run([root.path,project.path,String(v),cut.url.path,t,dest.path,"--prepare-ai"])
    let rank=Process();rank.executableURL=root.appendingPathComponent(".local/tools/venv/bin/python");rank.arguments=["-I",root.appendingPathComponent("Mac/thumbnail_portrait_rank.py").path,root.path,dest.path];rank.currentDirectoryURL=root;rank.standardOutput=FileHandle.nullDevice;rank.standardError=FileHandle.nullDevice
    try rank.run();rank.waitUntilExit()
    if rank.terminationStatus==0{try run(["--refresh-ai-portraits",root.path,dest.path])}
    try run(["--compose-ai",dest.path])
    message=rank.terminationStatus==0 ? "Három új portré • ChatGPT vizuális választás • új grafika nélkül." : "Három új portré • helyi rangsor (a ChatGPT nem elérhető)."
   } catch {message += " "+error.localizedDescription}
   let final=message
   DispatchQueue.main.async{[self] in running=nil;messages[v]=final}
  }
 }
 func portraitPlan(_ v:Int)->(URL,[String:Any])?{
  guard let d=candidates(v).first?.deletingLastPathComponent(),let data=try? Data(contentsOf:d.appendingPathComponent("ai-plan.json")),let plan=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any],let rows=plan["portraitCandidates"] as? [[String:Any]],!rows.isEmpty,exists(d.appendingPathComponent("portrait-candidates.jpg")) else{return nil}
  return (d,plan)
 }
 func portraitIDs(_ v:Int)->[Int] {
  (portraitPlan(v)?.1["portraitCandidates"] as? [[String:Any]] ?? []).compactMap{$0["id"] as? Int}
 }
 func showPortraits(_ v:Int){
  if let d=portraitPlan(v)?.0{NSWorkspace.shared.open(d.appendingPathComponent("portrait-candidates.jpg"))}
 }
 func swapPortrait(_ v:Int,_ slot:Int,_ id:Int){
  guard running==nil,(0..<3).contains(slot),let (src,original)=portraitPlan(v),
     let rows=original["portraitCandidates"] as? [[String:Any]],
     let row=rows.first(where:{$0["id"] as? Int==id}),let vs=row["videoSeconds"] as? Double,let ss=row["sourceSeconds"] as? Double,
     var frames=original["frames"] as? [[String:Double]],frames.count==3 else{return}
  frames[slot]=["videoSeconds":vs,"sourceSeconds":ss]
  var updated=original;updated["frames"]=frames;updated["portraitSelection"]="manual"
  var ids=original["portraitSelectedIds"] as? [Int] ?? [1,2,3]
  if ids.count==3{ids[slot]=id;updated["portraitSelectedIds"]=ids}
  let stamp=String(format:"%020lld",Int64(Date().timeIntervalSince1970*1000))
  let dest=base(v).appendingPathComponent(stamp+"-"+UUID().uuidString)
  let helper=Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/ThumbnailAuto")
  let plan=updated
  running=v;messages[v]="Portré cseréje • helyi kompozíció…"
  DispatchQueue.global(qos:.utility).async { [self] in
   var message="A portré módosítása nem sikerült; a korábbi képek megmaradtak."
   do{
    try fm.createDirectory(at:dest,withIntermediateDirectories:true)
    for name in ["portrait-candidates.jpg"]+(0..<3).flatMap({["background-\($0).png","run-\($0).json"]}){try fm.copyItem(at:src.appendingPathComponent(name),to:dest.appendingPathComponent(name))}
    try JSONSerialization.data(withJSONObject:plan).write(to:dest.appendingPathComponent("ai-plan.json"),options:.atomic)
    for args in [["--refresh-ai-portraits",root.path,dest.path],["--compose-ai",dest.path]]{
     let p=Process();p.executableURL=helper;p.arguments=args;p.currentDirectoryURL=root;p.standardOutput=FileHandle.nullDevice;p.standardError=FileHandle.nullDevice
     try p.run();p.waitUntilExit();guard p.terminationStatus==0 else{throw NSError(domain:"Portré",code:Int(p.terminationStatus))}
    }
    message="Portré kicserélve • új AI-hívás nélkül."
   }catch{}
   let result=message;DispatchQueue.main.async{[self] in running=nil;messages[v]=result}
  }
 }
 func title(_ v:Int)->String {String(read(file("YouTube/v\(v).txt")).prefix(while:{$0 != "\n"})).trimmingCharacters(in:.whitespacesAndNewlines)}
 func tick(_ cut:Cut?){
  guard enabled,running==nil,let cut=cut,candidates(cut.id).isEmpty else{return}
  let t=title(cut.id)
  guard t.count>=3,let info=try? cut.url.resourceValues(forKeys:[.contentModificationDateKey,.fileSizeKey]),let m=info.contentModificationDate,let n=info.fileSize else{return}
  let key="\(cut.id)|\(m.timeIntervalSince1970)|\(n)|"+t
  guard !attempted.contains(key) else{return}
  // Do not process a preview while its file is still changing.
  if stable[cut.id]?.0 != key {stable[cut.id]=(key,Date());return}
  guard let started=stable[cut.id]?.1,Date().timeIntervalSince(started)>=4 else{return}
  attempted.insert(key);start(version:cut.id,preview:cut.url,title:t)
 }
 func manual(_ v:Int,_ t:String){
  guard let cut=Cut.list().first(where:{$0.id==v}) else{messages[v]="Nincs lejátszható előzetes.";return}
  start(version:v,preview:cut.url,title:t)
 }
 func start(version v:Int,preview:URL,title:String){
  guard running==nil else{return}
  guard title.trimmingCharacters(in:.whitespacesAndNewlines).count>=3 else{messages[v]="Előbb add meg a videó címét.";return}
  let helper=Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/ThumbnailAuto")
  guard fm.isExecutableFile(atPath:helper.path) else{messages[v]="Hiányzik az automatikus indexképkészítő.";return}
  let stamp=String(format:"%020lld",Int64(Date().timeIntervalSince1970*1000))
  let dest=base(v).appendingPathComponent(stamp+"-"+UUID().uuidString)
  let wantsAI=creative
  running=v;messages[v]=wantsAI ? "ChatGPT kreatív indexképek készülnek • az eredeti portré helyben marad…":"Indexképek készülnek helyben…"
  DispatchQueue.global(qos:.utility).async { [self] in
   var result=""
   do{
    // Refresh the public reference cache at most once per week. If offline, use the existing cache.
    let refs=root.appendingPathComponent(".local/thumbnail-references/manifest.json")
    let last=(try? refs.resourceValues(forKeys:[.contentModificationDateKey]))?.contentModificationDate ?? .distantPast
    if Date().timeIntervalSince(last)>7*86400 {
     let p=Process(),inpipe=Pipe(),outpipe=Pipe()
     p.executableURL=root.appendingPathComponent(".local/tools/venv/bin/python")
     p.arguments=["-I",root.appendingPathComponent("Mac/youtube_studio.py").path]
     p.standardInput=inpipe;p.standardOutput=outpipe;p.standardError=FileHandle.nullDevice;p.currentDirectoryURL=root
     if let payload=try? JSONSerialization.data(withJSONObject:["action":"references","project":day,"version":v,"client":""]){
      do{try p.run();try inpipe.fileHandleForWriting.write(contentsOf:payload);try inpipe.fileHandleForWriting.close();_=outpipe.fileHandleForReading.readDataToEndOfFile();p.waitUntilExit()}catch{}
     }
    }
    func run(_ exe:URL,_ args:[String])throws->(Bool,String){
     let p=Process(),output=Pipe();p.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
     p.arguments=["-i",exe.path]+args;p.currentDirectoryURL=root;p.standardOutput=output;p.standardError=output
     try p.run();let raw=String(decoding:output.fileHandleForReading.readDataToEndOfFile(),as:UTF8.self);p.waitUntilExit()
     let last=raw.split(whereSeparator:\.isNewline).map(String.init).last(where:{$0.hasPrefix("Indexkép:")}) ?? "Az indexképkészítés nem sikerült."
     return(p.terminationStatus==0,last)
    }
    let args=[root.path,project.path,String(v),preview.path,title,dest.path]
    var ok=false;var failure=""
    if wantsAI{
     let prep=try run(helper,args+["--prepare-ai"]);failure=prep.1
     if prep.0{
      let python=root.appendingPathComponent(".local/tools/venv/bin/python")
      let ranking=try run(python,["-I",root.appendingPathComponent("Mac/thumbnail_portrait_rank.py").path,root.path,dest.path])
      if ranking.0{let refreshed=try run(helper,["--refresh-ai-portraits",root.path,dest.path]);guard refreshed.0 else{throw NSError(domain:"Portré",code:1,userInfo:[NSLocalizedDescriptionKey:refreshed.1])}}
      let ai=try run(root.appendingPathComponent(".local/tools/venv/bin/python"),["-I",root.appendingPathComponent("Mac/thumbnail_ai.py").path,root.path,dest.path]);failure=ai.1
      if ai.0{let final=try run(helper,["--compose-ai",dest.path]);ok=final.0;failure=final.1}
     }
     if ok && exists(dest.appendingPathComponent("manifest.json")){result="3 kreatív ChatGPT-változat elkészült • eredeti portrék • jóváhagyás szükséges."}
    }
    if !ok {
     // Never switch to a paid API. The clearly labelled local fallback is free.
     let local=try run(helper,args)
     if local.0 && exists(dest.appendingPathComponent("manifest.json")){result=wantsAI ? failure+" Helyi tartalék: 3 változat elkészült.":"3 helyi változat elkészült • válassz és ellenőrizd a képet."}
     else{result=local.1}
    }
   }catch{result="Indexképkészítés: "+error.localizedDescription}
   DispatchQueue.main.async{[self] in running=nil;messages[v]=result}
  }
 }
}
