import SwiftUI
import UniformTypeIdentifiers
import Combine
final class PublisherModel:ObservableObject {
 init(_ version:Int){self.version=version}
 let version:Int
 @Published var draft=""
 @Published var image=""
 @Published var channel=""
 @Published var client=""
 @Published var feedback=""
 @Published var busy=false
 @Published var confirmedID=""
 @Published var confirm=""
 @Published var kids=false
 @Published var paid=false
 @Published var synthetic=false
 @Published var approved=false
 @Published var reviewed=false
 @Published var adsChecked=false
 @Published var remoteID=""
 @Published var polls=0
 var videoReady:Bool {ExportFiles(version).hasVideo}
 var subtitlesReady:Bool {ExportFiles(version).hasSubtitle}
 func resetReview(){confirmedID="";reviewed=false;adsChecked=false}
 var destination:URL {file("YouTube/v\(version).txt")}
 func pick(_ types:[UTType])->String? {
  let dialog=NSOpenPanel()
  dialog.allowedContentTypes=types
  dialog.allowsMultipleSelection=false
  return dialog.runModal() == .OK ? dialog.url?.path:nil
 }
 func save()->Bool{
  do{
   try fm.createDirectory(at:destination.deletingLastPathComponent(),withIntermediateDirectories:true)
   try draft.write(to:destination,atomically:true,encoding:.utf8)
   feedback="Piszkozat mentve."
   return true
  }catch{feedback=error.localizedDescription;return false}
 }
 func run(_ op:String){
  guard !busy else{return}
  let lines=draft.components(separatedBy:"\n")
  let data:[String:Any]=["action":op,"project":day,"version":version,"title":lines.first ?? "","description":lines.dropFirst().joined(separator:"\n"),"image":image,"client":client,"channel":channel.components(separatedBy:" • ").last ?? "","kids":kids,"paid":paid,"synthetic":synthetic,"approved":op=="publish" ? (reviewed && adsChecked):approved,"confirmedID":confirmedID]
  guard let payload=try? JSONSerialization.data(withJSONObject:data) else{return}
  if op=="connect" || op=="account"{channel="";remoteID="";polls=0;resetReview();approved=false}
  busy=true;feedback=op=="connect" ? "Folytasd a Google bejelentkezési ablakában.":"Folyamatban… Maradjon nyitva a Studio."
  DispatchQueue.global(qos:.userInitiated).async { [self] in
   let p=Process(),input=Pipe(),output=Pipe()
   p.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
   p.arguments=["-i",root.appendingPathComponent(".local/tools/venv/bin/python").path,"-I",root.appendingPathComponent("Mac/youtube_studio.py").path]
   p.currentDirectoryURL=root;p.standardInput=input;p.standardOutput=output;p.standardError=FileHandle.nullDevice
   do{
    try p.run();try input.fileHandleForWriting.write(contentsOf:payload);try input.fileHandleForWriting.close()
    let msg=String(decoding:output.fileHandleForReading.readDataToEndOfFile(),as:UTF8.self).trimmingCharacters(in:.whitespacesAndNewlines)
    p.waitUntilExit()
    DispatchQueue.main.async{ [self] in
     busy=false;feedback=msg.isEmpty ? "A YouTube modul nem válaszolt.":msg
     if p.terminationStatus==0 && msg.hasPrefix("Csatlakoztatva • "){channel=msg}
     if op=="upload" && p.terminationStatus==0 {
      resetReview()
      remoteID=msg.components(separatedBy:" • ").dropFirst().first ?? ""
      polls=20
     }
     if op=="status" {
      resetReview()
      if p.terminationStatus==0 {remoteID=String(msg.prefix(while:{$0 != " "}))}
      if p.terminationStatus != 0 || !msg.contains("private •") || msg.contains("failed") || msg.contains("rejected"){polls=0}
      confirmedID=p.terminationStatus==0 && msg.contains("private • processed • magyar felirat kész") ? String(msg.prefix(while:{$0 != " "})):"";if !confirmedID.isEmpty{polls=0}}
     if op=="publish"{resetReview()}
    }
   }catch{DispatchQueue.main.async{ [self] in busy=false;feedback="Nem indult a helyi YouTube modul."}}
  }
 }
}
struct YouTubePanel:View {
 let version:Int
 @StateObject private var m:PublisherModel
 init(version:Int){self.version=version;_m=StateObject(wrappedValue:PublisherModel(version))}
 var body:some View {
  VStack(alignment:.leading,spacing:12){
   Text("1. Csatorna").font(.headline)
   Text(m.channel.isEmpty ? "Első alkalommal válaszd ki a Google Cloud asztali OAuth-kliensének JSON-fájlját. A hozzáférést a Mac kulcskarikája tárolja.":m.channel)
   HStack{
    Button("Google-csatlakozás…"){if let path=m.pick([.json]){m.client=path;m.run("connect")}}
    Button("Mentett csatorna"){m.run("account")}
    Link("Google Cloud",destination:URL(string:"https://console.cloud.google.com/auth/clients")!)
   }
   Divider()
   Text("2. A v\(version) feltöltési csomagja").font(.headline)
   Text("Első sor a cím, alatta a leírás és a fejezetek. Csak az azonos verziójú 4K videó és magyar felirat tölthető fel.")
   TextEditor(text:$m.draft).frame(height:165).padding(6).background(.white).onChange(of:m.draft){_,_ in m.approved=false}
   HStack{
    Button("Piszkozat mentése"){_=m.save()}
    Button("Indexkép…"){if let path=m.pick([.png,.jpeg]){m.image=path;m.approved=false}}
    Text(m.image.isEmpty ? "JPG vagy PNG":URL(fileURLWithPath:m.image).lastPathComponent)
    Button("Előzetes próbája"){m.run("preview")}
    Button("Végleges ellenőrzés"){m.run("check")}
   }
   HStack(spacing:18){
    ForEach(["Végleges 4K60","Végleges SRT","Indexkép"].indices,id:\.self){i in
     let found=[m.videoReady,m.subtitlesReady,!m.image.isEmpty && exists(URL(fileURLWithPath:m.image))][i]
     Label(["Végleges 4K60","Végleges SRT","Indexkép"][i],systemImage:found ? "checkmark.circle.fill":"minus.circle").foregroundStyle(found ? Color.green:Color.secondary)
    }
   }
   Text("Az előzetes próbája a fejezeteket és a felirat időzítését vizsgálja. Egyik ellenőrzés sem tölt fel fájlt.").font(.caption)
   if let pic=NSImage(contentsOfFile:m.image){Image(nsImage:pic).resizable().scaledToFit().frame(height:105)}
   Toggle("Gyerekeknek készült",isOn:$m.kids)
   Toggle("Fizetett promóciót tartalmaz",isOn:$m.paid)
   Toggle("Valósághű módosított vagy szintetikus tartalmat tartalmaz",isOn:$m.synthetic)
   .onChange(of:[m.kids,m.paid,m.synthetic]){_,_ in m.approved=false}
   Toggle("Ellenőriztem a három nyilatkozatot, a jogokat és a feltöltési csomagot.",isOn:$m.approved)
   Button("Privát feltöltés…"){m.confirm="upload"}.disabled(!m.approved || m.channel.isEmpty || m.image.isEmpty || !m.videoReady || !m.subtitlesReady)
   Divider()
   Text("3. Közzététel").font(.headline)
   Text("A privát feltöltés után a Studio 30 másodpercenként ellenőrzi a feldolgozást és a magyar feliratot, legfeljebb 10 percig, amíg ez a lap nyitva van. A hirdetéseket videónként ellenőrizd a YouTube Studióban.")
   HStack{
    Button("Állapot ellenőrzése"){m.run("status")}.disabled(m.channel.isEmpty)
    Link("YouTube Studio",destination:URL(string:"https://studio.youtube.com/")!)
   }
   if m.remoteID.range(of:"^[A-Za-z0-9_-]{11}$",options:.regularExpression) != nil {
    Link("Feltöltött videó megnyitása • Bevételszerzés és ellenőrzések",destination:URL(string:"https://studio.youtube.com/video/\(m.remoteID)/edit")!)
   }
   if !m.confirmedID.isEmpty {
    Text("Videóazonosító • "+m.confirmedID)
    Toggle("Ellenőriztem a bevételszerzés állapotát és a tartalom közbeni hirdetéseket.",isOn:$m.adsChecked)
    Toggle("Átnéztem a szerzői jogokat, a hirdetőbarát besorolást és a 4K minőséget.",isOn:$m.reviewed)
    Button("Nyilvános közzététel…"){m.confirm="publish"}.disabled(!m.reviewed || !m.adsChecked)
   }
   if m.busy {ProgressView().controlSize(.small)}
   Text(m.feedback).foregroundStyle(rose).textSelection(.enabled)
  }.disabled(m.busy) .onAppear{if m.image.isEmpty{m.image=ExportFiles(version).thumbnail?.path ?? ""};if m.draft.isEmpty{m.draft=read(m.destination)};if m.channel.isEmpty{m.run("account")}}
  .task(id:m.polls){
   guard m.polls>0 else{return}
   do{try await Task.sleep(for:.seconds(30))}catch{return}
   guard !Task.isCancelled,m.polls>0 else{return}
   m.polls-=1
   if !m.busy{m.run("status")}
  }
  .alert(m.confirm=="upload" ? "Privát feltöltés a YouTube-ra?":"Nyilvánosan megjelenhet a videó?",isPresented:Binding(get:{!m.confirm.isEmpty},set:{_ in})){
   Button("Mégsem",role:.cancel){m.confirm=""}
   Button(m.confirm=="upload" ? "Privát feltöltés":"Közzététel"){let op=m.confirm;m.confirm="";m.run(op)}
  } message:{Text(m.channel+"\n"+(m.confirm=="upload" ? "v\(version) • videó, cím, leírás, indexkép és magyar felirat\n"+String(m.draft.prefix(while:{$0 != "\n"})):"A feltöltött videó mindenki számára látható lesz. "+m.confirmedID))}
 }
}
