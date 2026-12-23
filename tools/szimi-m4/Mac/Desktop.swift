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
let movie = file("Final-v4/Haul-v4-4K60.mp4")
let subs = file("Final-v4/Haul-v4-4K60.hu.srt")
let notes = file("Munka/Jelenetkeresek")
let rose = Color(red:0.63,green:0.21,blue:0.32)
let stages = ["Felvételek","Beszéd és felirat","Termékek és árak","Jelenetek átnézése","Kész videó"]
let hints = ["Kamerák és eredetik","Magyar szöveg","Blokkok egyeztetése","Lejátszás és kérés","Videó és felirat"]
let icons = ["video","waveform","tag","play.rectangle","film"]
func stamp(_ t:Double)->String { String(format:"%02d:%02d.%03d",Int(t)/60,Int(t)%60,Int(t*1000)%1000) }
final class DeskModel: ObservableObject {
 @Published var page = exists(movie) ? 3 : 0
 @Published var player = AVPlayer(url:movie)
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
 func refresh(){
  model.status = read(queue.appendingPathComponent("allapot.txt"))
  if model.status.contains(" • 20") { model.status = model.status.hasPrefix("Kész") ? "Az utolsó feladat elkészült" : "Hiba • Nézd meg a feladatsort" }
  model.saved = ((try? fm.contentsOfDirectory(atPath:notes.path)) ?? []).filter{$0.hasSuffix(".txt")}.sorted().reversed()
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
   if exists(movie){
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
   } else {Text("A jelenetek lejátszásához elkészült v4 export szükséges.")}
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
   if exists(subs){card("captions.bubble","A kész videó magyar felirata","Külön SRT fájl, a végleges vágás időzítésével.","Mutasd"){reveal(subs)}
    Text(read(subs)).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)
   }
  case 2:
   card("doc.text.viewfinder","Blokkfotók beolvasása","A Mac kiolvassa a képekről a szöveget. Az árakat és a kedvezményeket utána ellenőrizni kell.","Beolvasás"){model.job="ocr"}
   TextField("Termék keresése",text:$model.search).textFieldStyle(.roundedBorder)
   ForEach(Array(read(file("Munka/master4/Arak.tsv")).components(separatedBy:"\n").dropFirst().enumerated()),id:\.offset){_,line in
    let fields=line.components(separatedBy:"\t")
    if fields.count>=12 && (model.search.isEmpty || fields[2].localizedCaseInsensitiveContains(model.search)){
     HStack{Text(fields[2]);Spacer();Text(fields[3]+" "+fields[4]);Text(fields[7]+" Ft").bold().frame(width:90,alignment:.trailing)}.padding(9).background(.white,in:RoundedRectangle(cornerRadius:8))
    }
   }
  case 3:review
  default:
   if exists(movie){card("film","4K · 60 fps","A kész Haul videó megnyitása a Finderben. Feltöltés nem indul.","Videó mutatása"){reveal(movie)}}
   if exists(subs){card("text.bubble","Magyar felirat","Ezt a fájlt külön töltsd fel a YouTube felirataihoz.","SRT mutatása"){reveal(subs)}}
   card("checklist","Publikálás előtt","Nézd át az ellenőrzőlistát és a mentett kéréseket. A kérések végrehajtása külön lépés.","Lista mutatása"){reveal(file("Kész anyag/Checklista.md"))}
  }
 }
 var body:some View {
  HStack(spacing:0){
   VStack(alignment:.leading,spacing:16){
    Text("Beauty by Szimi").font(.system(size:24,weight:.bold,design:.serif)).foregroundStyle(rose)
    Text("VIDEÓSTÚDIÓ").tracking(3).font(.caption).padding(.bottom,18)
    ForEach(0..<5){i in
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
     Text(project.lastPathComponent+"    /    HAUL    •    v4").font(.caption.bold()).tracking(2).foregroundStyle(rose)
     Text(stages[model.page]).font(.system(size:30,weight:.bold,design:.serif))
     HStack{ForEach(0..<5){i in Capsule().fill(i==model.page ? rose : rose.opacity(0.13)).frame(height:4)}}
     if !model.message.isEmpty{Text(model.message).foregroundStyle(rose)}
     content
     if model.page<4{HStack{Spacer();Button("Tovább  →  "+stages[model.page+1]){model.player.pause();model.page+=1;model.message=""}.controlSize(.large)}}
    }.padding(28)
   }.id(model.page).frame(maxWidth:.infinity).background(Color(red:0.975,green:0.96,blue:0.95))
  }.frame(minWidth:940,minHeight:680).tint(rose).preferredColorScheme(.light).onAppear{refresh()}.onReceive(timer){_ in refresh()}.onDisappear{model.player.pause()}
  .alert("Indulhat a feldolgozás?",isPresented:Binding(get:{!model.job.isEmpty},set:{_ in})){
   Button("Mégsem",role:.cancel){model.job=""};Button("Indítás"){submit()}
  }message:{Text("A Szimi M4 háttérfolyamat új feladatot kap. A kész videó változatlan marad.")}
 }
}
@main struct StudioDesk:App {
 var body:some Scene { Window("Beauty by Szimi  •  Videóstúdió",id:"studio"){Desk()}.defaultSize(width:1120,height:800) }
}
