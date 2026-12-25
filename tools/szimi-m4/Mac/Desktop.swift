import Combine
import SwiftUI
import AVKit

let fm = FileManager.default
let root = Bundle.main.bundleURL.deletingLastPathComponent()
func read(_ u:URL)->String { (try? String(contentsOf:u,encoding:.utf8))?.trimmingCharacters(in:.whitespacesAndNewlines) ?? "" }
let day = read(root.appendingPathComponent(".aktualis"))
let project = root.appendingPathComponent(day)
let queue = root.appendingPathComponent("M4-sor")
func file(_ s:String)->URL { project.appendingPathComponent(s) }
func exists(_ u:URL)->Bool { fm.fileExists(atPath:u.path) }
struct Cut: Identifiable, Hashable {
 let id:Int
 let url:URL
 var subtitle:URL {url.deletingPathExtension().appendingPathExtension("hu.srt")}
 var prices:URL {file("04-Elozetes/Arak-v\(id).tsv")}
 static func list()->[Cut] {
  let urls=(try? fm.contentsOfDirectory(at:file("04-Elozetes"),includingPropertiesForKeys:nil)) ?? []
  return urls.compactMap { u -> Cut? in
   let name=u.lastPathComponent
   guard name.hasPrefix("Szimi-Haul-v"),name.hasSuffix(".mp4"),
    let n=Int(name.dropFirst("Szimi-Haul-v".count).dropLast(4)),n>0,
    name=="Szimi-Haul-v\(n).mp4" else{return nil}
   return Cut(id:n,url:u)
  }.sorted{$0.id > $1.id}
 }
}
struct ExportFiles {
 let id:Int
 init(_ id:Int){self.id=id}
 var stem:String {"Final-v\(id)/Haul-v\(id)-4K60"}
 var video:URL {file(stem+".mp4")}
 var subtitle:URL {file(stem+".hu.srt")}
 var thumbnail:URL? {
  if let saved=UserDefaults.standard.string(forKey:"studio.thumbnail."+day+".v"+String(id)){let url=URL(fileURLWithPath:saved);if available(url){return url}}
  return ["jpg","jpeg","png"].map{file("YouTube/Szimi-Haul-v\(id)-indexkep."+$0)}.first(where:available)
 }
 func available(_ url:URL)->Bool {
  guard let info=try? url.resourceValues(forKeys:[.isRegularFileKey,.fileSizeKey,.isSymbolicLinkKey]) else{return false}
  return info.isRegularFile==true && info.isSymbolicLink != true && (info.fileSize ?? 0)>0
 }
 var hasSubtitle:Bool {available(subtitle)}
 var hasVideo:Bool {
  guard available(video),let info=try? video.resourceValues(forKeys:[.contentModificationDateKey,.fileSizeKey]),let date=info.contentModificationDate,let size=info.fileSize else{return false}
  if let last=Self.cache[video],last.0==date,last.1==size{return last.2}
  let asset=AVURLAsset(url:video)
  let valid=asset.isPlayable && asset.duration.seconds>0 && asset.tracks(withMediaType:.video).contains{t in
   t.naturalSize==CGSize(width:3840,height:2160) && abs(t.nominalFrameRate-60)<0.1
  } && !asset.tracks(withMediaType:.audio).isEmpty
  Self.cache[video]=(date,size,valid)
  return valid
 }
 private static var cache:[URL:(Date,Int,Bool)]=[:]
 var status:String {hasVideo ? "v\(id) · Előzetes és végleges 4K60 elkészült" : "v\(id) · Csak az előzetes készült el"}
}
let notes = file("Munka/Jelenetkeresek")
let rose = Color(red:0.63,green:0.21,blue:0.32)
let stages = ["Felvételek","Beszéd és felirat","Termékek és árak","Jelenetek átnézése","Végleges export","YouTube","AI-feladatok"]
let hints = ["Kamerák és eredetik","Magyar szöveg","Blokkok egyeztetése","Lejátszás és kérés","Videó és felirat","Feltöltés és közzététel","Automatikus modellválasztás"]
let icons = ["video","waveform","tag","play.rectangle","film","play.tv","cpu"]
func stamp(_ t:Double)->String { String(format:"%02d:%02d.%03d",Int(t)/60,Int(t)%60,Int(t*1000)%1000) }
final class DeskModel: ObservableObject {
 @Published var page = 3
 let player = AVPlayer()
 @Published var cuts:[Cut]=[]
 @Published var current:Cut?
 var drafts:[Int:(String,Double?)]=[:]
 var sizes:[Int:Int]=[:]
 var maps:[Int:Scenes]=[:]
 var checked:[URL:(Date,Bool)]=[:]
 func scan(){
  let ready=Cut.list().filter { cut in
   guard let date=(try? cut.url.resourceValues(forKeys:[.contentModificationDateKey]))?.contentModificationDate else{return false}
   if let cached=checked[cut.url], cached.0==date {return cached.1}
   let asset=AVURLAsset(url:cut.url)
   let ok=asset.isPlayable && asset.duration.seconds>0 && !asset.tracks(withMediaType:.video).isEmpty
   if ok {
    let count=Int((asset.duration.seconds*30).rounded())
    sizes[cut.id]=count
    maps[cut.id]=Scenes(project,cut.id,count)
   }
   checked[cut.url]=(date,ok)
   return ok
  }
  if cuts != ready {cuts=ready}
  if current == nil || !ready.contains(where:{$0==current}) {select(ready.first)}
 }
 var pending:(frame:Int,rate:Float)?
 var anchor:(origin:Int,frame:Int,key:Int,landed:Int)?
 var observer:NSKeyValueObservation?
 func select(_ cut:Cut?){
  guard cut != current else{return}
  let seconds=player.currentTime().seconds
  let frame=pending?.frame ?? (seconds.isFinite ? max(0,Int(floor(seconds*30+0.0001))) : 0)
  let rate=pending?.rate ?? player.rate
  observer=nil
  player.pause()
  player.currentItem?.cancelPendingSeeks()
  pending=nil
  let previous=current
  if let old=previous {drafts[old.id]=(note,mark)}
  current=cut
  let draft=drafts[cut?.id ?? 0]
  note=draft?.0 ?? ""; mark=draft?.1; message="";saved=[]
  guard let target=cut else{player.replaceCurrentItem(with:nil);anchor=nil;return}
  let item=AVPlayerItem(url:target.url)
  player.replaceCurrentItem(with:item)
  guard let old=previous else{return}
  var dest=min(frame,max(0,(sizes[target.id] ?? 1)-1))
  if let from=maps[old.id],let to=maps[target.id] {
   let index=min(frame,from.frames.count-1)
   if anchor?.landed != index {anchor=(old.id,index,from.frames[index],index)}
   if let point=anchor {
    let (pos,exact)=to.locate(point.key)
    dest=target.id==point.origin ? point.frame : pos
    anchor?.landed=dest
    if !exact {message="Ezt a részt kivágtuk. A legközelebbi megmaradt képkockát mutatom."}
   }
  } else {
   anchor=nil
   message="Nincs pontos vágási lista. Az azonos időponthoz ugrottam."
  }
  let landing=dest
  pending=(landing,rate)
  observer=item.observe(\.status,options:[.initial,.new]){[weak self] item,_ in
   DispatchQueue.main.async {
    guard let self=self,self.player.currentItem === item,self.observer != nil,item.status != .unknown else{return}
    self.observer=nil
    guard item.status == .readyToPlay else{self.pending=nil;self.message="Az előzetes nem tölthető be.";return}
    self.player.seek(to:CMTime(value:Int64(landing),timescale:30),toleranceBefore:.zero,toleranceAfter:.zero){[weak self] ok in
     DispatchQueue.main.async {
      guard let self=self,self.player.currentItem === item else{return}
      self.pending=nil
      if ok && rate>0 && self.page==3 {self.player.rate=rate}
     }
    }
   }
  }
 }
 @Published var note = ""
 @Published var mark:Double?
 @Published var message = ""
 @Published var saved = [String]()
 @Published var status = ""
 @Published var job = ""
 @Published var search = ""
}
struct MoviePane:NSViewRepresentable {
 let player:AVPlayer
 func makeNSView(context:Context)->AVPlayerView {
  let v=AVPlayerView()
  v.player=player
  v.controlsStyle = .floating
  return v
 }
 func updateNSView(_ v:AVPlayerView, context:Context){}
}
struct Desk:View {
 @StateObject private var model = DeskModel()
 let timer = Timer.publish(every:2,on:.main,in:.common).autoconnect()
 var movie:URL {model.current?.url ?? file(".no-preview")}
 var subs:URL {model.current?.subtitle ?? file(".no-subtitle")}
 var versionBar:some View {
  HStack {
   Text(project.lastPathComponent+"   /   HAUL").font(.caption.bold()).tracking(1).foregroundStyle(rose)
   Spacer()
   if let active=model.current {
    Picker("Verzió",selection:Binding(get:{active.id},set:{ n in
     if let choice=model.cuts.first(where:{$0.id==n}) {model.select(choice);refresh()}
    })){
     ForEach(model.cuts){ c in
      Text("v"+String(c.id)+(c==model.cuts.first ? " · Legfrissebb" : "")).tag(c.id)
     }
    }.frame(width:225)
    if active != model.cuts.first {
     Button("Legfrissebb"){model.select(model.cuts.first);refresh()}
    }
   }
  }
 }
 func refresh(){
  model.scan()
  ThumbnailJobs.shared.tick(model.cuts.first)
  model.status = read(queue.appendingPathComponent("allapot.txt"))
  if model.status.contains(" • 20") { model.status = model.status.hasPrefix("Kész") ? "Feladatsor · Utolsó művelet kész" : "Hiba • Nézd meg a feladatsort" }
  model.saved = ((try? fm.contentsOfDirectory(atPath:notes.path)) ?? []).filter{$0.hasSuffix(".txt") && read(notes.appendingPathComponent($0)).hasPrefix(movie.lastPathComponent+" • ")}.sorted().reversed()
 }
 func reveal(_ url:URL){ NSWorkspace.shared.activateFileViewerSelecting([url]) }
 func save(){
  guard let t = model.mark, !model.note.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty else{return}
  do{
   try fm.createDirectory(at:notes,withIntermediateDirectories:true)
   let path = notes.appendingPathComponent("\(Int(Date().timeIntervalSince1970))-\(UUID().uuidString).txt")
   try "\(movie.lastPathComponent) • \(stamp(t))\n\(model.note)".write(to:path,atomically:true,encoding:.utf8)
   model.note="";model.mark=nil;model.message="Elmentve ezen a Macen. A videó változatlan.";refresh()
  }catch{model.message=error.localizedDescription}
 }
 func submit(){
  let proc=Process()
  proc.executableURL=root.appendingPathComponent(".hang/bin/python")
  proc.arguments=["-I",root.appendingPathComponent("Mac/m4.py").path,"submit",model.job]
  proc.currentDirectoryURL=root
  do{try proc.run();proc.waitUntilExit();model.message=proc.terminationStatus==0 ? "Sorba állítva. Az eredményt a Feladatsorban találod." : "Nem sikerült elindítani."}catch{model.message=error.localizedDescription}
  model.job=""
 }
 func card(_ icon:String,_ title:String,_ detail:String,_ button:String,_ action:@escaping ()->Void)->some View {
  HStack(spacing:16){
   Image(systemName:icon).font(.title2).foregroundStyle(rose).frame(width:32)
   VStack(alignment:.leading,spacing:6){Text(title).font(.headline);Text(detail).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)}
   Spacer()
   Button(button,action:action).controlSize(.large)
  }.padding(20).background(.white,in:RoundedRectangle(cornerRadius:15))
 }
 var review:some View {
  VStack(alignment:.leading,spacing:10){
   if model.current != nil {
    MoviePane(player:model.player).aspectRatio(16/9,contentMode:.fit).frame(maxHeight:410).background(.black).clipShape(RoundedRectangle(cornerRadius:14))
    HStack{
     Button("Jelenet megjelölése"){
      model.player.pause();let t=model.player.currentTime().seconds
      if t.isFinite {model.mark=t;model.message=""}
     }.buttonStyle(.borderedProminent)
     Text(model.mark.map{stamp($0)} ?? "Állítsd meg ott, ahol változtatnál.").monospacedDigit()
     Spacer()
     Button("−5 mp"){model.player.seek(to:CMTime(seconds:max(0,model.player.currentTime().seconds-5),preferredTimescale:600))}
    }
    HStack{
     TextField("Mit változtassunk? Például itt legyen halkabb a zene.",text:$model.note).textFieldStyle(.roundedBorder)
     Button("Kérés mentése"){save()}.disabled(model.mark == nil || model.note.isEmpty)
    }
    Text("A kérés helyben marad. Az AI-nak szánt szöveget külön másolhatod ki.").font(.callout).foregroundStyle(.secondary)
    ForEach(model.saved,id:\.self){name in
     let body = read(notes.appendingPathComponent(name))
     card("bookmark",String(body.prefix(while:{$0 != "\n"})),String(body.drop(while:{$0 != "\n"}).dropFirst()),"Másolás AI-hoz"){
      NSPasteboard.general.clearContents();NSPasteboard.general.setString(body,forType:.string);model.message="A kérés a vágólapon van."
     }
    }
   } else {Text("Még nincs lejátszható előzetes. A lista automatikusan frissül.")}
  }
 }
 @ViewBuilder var content:some View {
  switch model.page {
  case 0:
   ForEach(["01-Szembol","01-Olympus","03-Blokkok"],id:\.self){s in
    let list = ((try? fm.contentsOfDirectory(atPath:file(s).path)) ?? []).filter{!$0.hasPrefix(".")}.sorted()
    card("folder",s,list.isEmpty ? "Még üres" : list.joined(separator:"  ·  "),"Megnyitás"){NSWorkspace.shared.open(file(s))}
   }
   card("video","Kisebb videó a gyors átnézéshez","Az elsődleges felvételből 720p másolat készül. Az eredeti megmarad.","Másolat készítése"){model.job="proxy"}
  case 1:
   card("mic","Beszéd felismerése","A kijelölt főhangot helyben magyar szöveggé alakítja. Előtte ellenőrizd, melyik kamerán van a jobb hang.","Átírás indítása"){model.job="asr"}
   if exists(subs){card("captions.bubble","A kiválasztott előzetes magyar felirata","Külön SRT fájl, az előzetes időzítésével.","Mutasd"){reveal(subs)}
    Text(read(subs)).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)
   } else {Text("Ehhez a változathoz még nincs külön magyar felirat.")}
  case 2:
   card("doc.text.viewfinder","Blokkfotók beolvasása","A Mac kiolvassa a képekről a szöveget. Az árakat és a kedvezményeket utána ellenőrizni kell.","Beolvasás"){model.job="ocr"}
   TextField("Termék keresése",text:$model.search).textFieldStyle(.roundedBorder)
   ForEach(Array(read(model.current?.prices ?? file(".no-prices")).components(separatedBy:"\n").dropFirst().enumerated()),id:\.offset){_,line in
    let fields=line.components(separatedBy:"\t")
    if fields.count>=12 && (model.search.isEmpty || fields[2].localizedCaseInsensitiveContains(model.search)){
     HStack{Text(fields[2]);Spacer();Text(fields[3]+" "+fields[4]);Text(fields[7]+" Ft").bold().frame(width:90,alignment:.trailing)}.padding(9).background(.white,in:RoundedRectangle(cornerRadius:8))
    }
   }
  case 3:review
  case 6:StudioAIPanel(subtitle:subs,version:model.current?.id).id(model.current?.id)
  case 5:if let cut=model.current {YouTubePanel(version:cut.id).id(cut.id)} else {Text("Nincs kiválasztott verzió.")}
  default:
   if let cut=model.current {
    let files=ExportFiles(cut.id)
    card("play.rectangle","v\(cut.id) · Előzetes",cut.url.lastPathComponent,"Átnézés"){model.page=3}
    if files.hasVideo {
     card("film","v\(cut.id) · Végleges 4K60",files.video.lastPathComponent,"Videó mutatása"){reveal(files.video)}
    } else {
     Label(files.available(files.video) ? "A 4K60 fájl még nem lejátszható vagy nem megfelelő formátumú." : "A v\(cut.id) végleges 4K60 videója még nem készült el.",systemImage:"film")
    }
    if files.hasSubtitle {
     card("text.bubble","v\(cut.id) · Végleges magyar felirat",files.subtitle.lastPathComponent,"SRT mutatása"){reveal(files.subtitle)}
    } else {Label("A v\(cut.id) végleges magyar felirata még hiányzik.",systemImage:"captions.bubble")}
    if let image=files.thumbnail {card("photo","v\(cut.id) · YouTube-indexkép",image.lastPathComponent,"Kép mutatása"){reveal(image)}}
   } else {Text("Nincs kiválasztott verzió.")}
   if exists(file("Kész anyag/Checklista.md")) {card("checklist","Közös ellenőrzőlista","Nézd át az ellenőrzőlistát és a mentett kéréseket. A kérések végrehajtása külön lépés.","Lista mutatása"){reveal(file("Kész anyag/Checklista.md"))}}
  }
 }
 var body:some View {
  HStack(spacing:0){
   VStack(alignment:.leading,spacing:10){
    Text("Beauty by Szimi").font(.system(size:24,weight:.bold,design:.serif)).foregroundStyle(rose)
    Text("VIDEÓSTÚDIÓ").tracking(3).font(.caption).padding(.bottom,18)
    ForEach(stages.indices,id:\.self){i in
     Button{model.player.pause();model.page=i;model.message=""}label:{
      HStack(spacing:12){Image(systemName:icons[i]).frame(width:22);VStack(alignment:.leading,spacing:4){Text("\(i+1). "+stages[i]).bold();Text(hints[i]).font(.caption)};Spacer()}.padding(12).background(model.page==i ? rose : Color.clear,in:RoundedRectangle(cornerRadius:12)).foregroundStyle(model.page==i ? Color.white : Color.primary)
     }.buttonStyle(.plain)
    }
    Spacer()
    Label(model.status,systemImage:"waveform.path.ecg").font(.callout)
    Button("Feladatsor és eredmények"){NSWorkspace.shared.open(queue)}
   }.padding(20).frame(width:255).background(.white)
   ScrollView{
    VStack(alignment:.leading,spacing:15){
     versionBar
     if let cut=model.current {
      let files=ExportFiles(cut.id)
      Label(files.status,systemImage:files.hasVideo ? "checkmark.circle.fill":"clock").font(.headline)
       .foregroundStyle(files.hasVideo ? Color.green : rose)
       .padding(10).frame(maxWidth:.infinity,alignment:.leading).background(.white,in:RoundedRectangle(cornerRadius:10))
     }
     Text(stages[model.page]).font(.system(size:30,weight:.bold,design:.serif))
     HStack{ForEach(stages.indices,id:\.self){i in Capsule().fill(i==model.page ? rose : rose.opacity(0.13)).frame(height:4)}}
     if !model.message.isEmpty{Text(model.message).foregroundStyle(rose)}
     content
     if model.page<5{HStack{Spacer();Button("Tovább  →  "+stages[model.page+1]){model.player.pause();model.page+=1;model.message=""}.controlSize(.large)}}
    }.padding(28)
   }.id(model.page).frame(maxWidth:.infinity).background(Color(red:0.975,green:0.96,blue:0.95))
  }.frame(minWidth:940,minHeight:680).tint(rose).preferredColorScheme(.light).onAppear{refresh();model.select(model.cuts.first);refresh()}.onReceive(timer){_ in refresh()}.onDisappear{model.player.pause()}
  .alert("Indulhat a feldolgozás?",isPresented:Binding(get:{!model.job.isEmpty},set:{_ in})){
   Button("Mégsem",role:.cancel){model.job=""};Button("Indítás"){submit()}
  }message:{Text("A Szimi M4 háttérfolyamat új feladatot kap. A kész videó változatlan marad.")}
 }
}
@main struct StudioDesk:App {
 var body:some Scene { Window("Beauty by Szimi  •  Videóstúdió",id:"studio"){Desk().onAppear{if let u=Bundle.main.url(forResource:"SzimiStudio",withExtension:"icns"),let icon=NSImage(contentsOf:u){NSApp.applicationIconImage=icon}}}.defaultSize(width:1120,height:800) }
}
