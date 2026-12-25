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
 var selectedKey:String {"studio.thumbnail."+day+".v"+String(version)}
 func chooseThumbnail(_ url:URL){image=url.path;approved=false;UserDefaults.standard.set(url.path,forKey:selectedKey)}
 var candidates:[URL] {
  let dir=file("YouTube/Valtozatok-v\(version)");return ((try? fm.contentsOfDirectory(at:dir,includingPropertiesForKeys:nil)) ?? []).filter{["jpg","png","jpeg"].contains($0.pathExtension.lowercased()) && !$0.lastPathComponent.hasPrefix(".")}.sorted{$0.lastPathComponent<$1.lastPathComponent}
 }
 var references:[URL] {
  let dir=root.appendingPathComponent(".local/thumbnail-references")
  guard let data=try? Data(contentsOf:dir.appendingPathComponent("manifest.json")),let manifest=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any],let rows=manifest["references"] as? [[String:String]] else{return []}
  return rows.compactMap{row in guard let name=row["file"],name==URL(fileURLWithPath:name).lastPathComponent else{return nil};return dir.appendingPathComponent(name)}.filter{exists($0)}
 }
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
 @ObservedObject private var thumbnails=ThumbnailJobs.shared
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
   Text("Márkaindexképek és választható változatok").font(.headline)
   HStack{Button("Korábbi indexképek összegyűjtése"){m.run("references")};Text("\(m.references.count) csatornareferencia").foregroundStyle(.secondary)}
   if !m.references.isEmpty{ScrollView(.horizontal){HStack{ForEach(m.references,id:\.self){u in if let pic=NSImage(contentsOf:u){Image(nsImage:pic).resizable().scaledToFit().frame(width:125,height:76).onTapGesture{NSWorkspace.shared.open(u)}}}}}}
   HStack{Button("Változatok frissítése"){m.objectWillChange.send()};Button("Mappa megnyitása"){let u=file("YouTube/Valtozatok-v\(version)");try? fm.createDirectory(at:u,withIntermediateDirectories:true);NSWorkspace.shared.open(u)};Button("Indexkép szabályai"){NSWorkspace.shared.open(root.appendingPathComponent("Kozos/Branding/BeautyBySzimi_indexkep_prompt.md"))}}
   Toggle("Automatikus három indexkép minden új videóhoz",isOn:Binding(get:{thumbnails.enabled},set:{thumbnails.enabled=$0}))
   Picker("Indexkép-készítő",selection:Binding(get:{thumbnails.creative},set:{thumbnails.creative=$0})){
    Text("Kreatív · ChatGPT").tag(true);Text("Takarékos · helyi").tag(false)
   }.pickerStyle(.segmented).disabled(thumbnails.running != nil)
   Text(thumbnails.creative ? "A ChatGPT az előfizetési keretből készít három különböző grafikai hátteret. Egy helyi előszűrés után a ChatGPT a kis méretű portréjelölteket rangsorolja; az eredeti kép helyben marad. Fizetős API nincs.":"A helyi készítő nem fogyaszt ChatGPT-keretet.").font(.caption).foregroundStyle(.secondary)

   HStack{
    Button("Három új indexkép készítése"){thumbnails.manual(version,String(m.draft.prefix(while:{$0 != "\n"})))}.buttonStyle(.borderedProminent).disabled(thumbnails.running != nil || m.draft.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty)
    if thumbnails.canRepair(version){Button("Jobb portrék keresése"){thumbnails.repair(version)}.disabled(thumbnails.running != nil)}
    if !thumbnails.portraitIDs(version).isEmpty{Button("Portréjelöltek megtekintése"){thumbnails.showPortraits(version)}}
    if thumbnails.running==version {ProgressView().controlSize(.small)}
    Text(thumbnails.messages[version] ?? (thumbnails.candidates(version).isEmpty ? "A mentett cím és a kész előzetes után indul." : "Három automatikus változat elérhető.")).font(.caption).foregroundStyle(.secondary)
   }
   if !thumbnails.candidates(version).isEmpty{
    HStack{Text("Automatikusan készített változatok").font(.subheadline.bold());Spacer();Button("Automatikus képek mappája"){NSWorkspace.shared.open(thumbnails.base(version))}}
    LazyVGrid(columns:[GridItem(.adaptive(minimum:200))],spacing:12){ForEach(thumbnails.candidates(version),id:\.self){u in
     VStack(alignment:.leading,spacing:4){if let pic=NSImage(contentsOf:u){Image(nsImage:pic).resizable().scaledToFit()};Text(u.deletingPathExtension().lastPathComponent).font(.caption.bold());HStack{Button(m.image==u.path ? "Kiválasztva ✓":"Ezt választom"){m.chooseThumbnail(u)};Button("Nagyítás"){NSWorkspace.shared.open(u)}}
      if let slot=ThumbnailJobs.names.firstIndex(of:u.lastPathComponent),!thumbnails.portraitIDs(version).isEmpty{
       Menu("Portré csere"){ForEach(thumbnails.portraitIDs(version),id:\.self){i in Button("Képkocka \(i)"){thumbnails.swapPortrait(version,slot,i)}}}.disabled(thumbnails.running != nil)
      }
     }.padding(6).background(m.image==u.path ? Color.green.opacity(0.13):Color.white,in:RoundedRectangle(cornerRadius:10))
    }}
    Text("Ellenőrizd, hogy valóban Szimi szerepel rajta, a felirat hiteles és az egész arc látható.").font(.caption).foregroundStyle(.secondary)
   }
   if !m.candidates.isEmpty{
    Text("Korábban készített változatok").font(.subheadline.bold())
    LazyVGrid(columns:[GridItem(.adaptive(minimum:200))],spacing:12){ForEach(m.candidates,id:\.self){u in
     VStack(alignment:.leading,spacing:4){if let pic=NSImage(contentsOf:u){Image(nsImage:pic).resizable().scaledToFit()};Text(u.deletingPathExtension().lastPathComponent).font(.caption.bold());HStack{Button(m.image==u.path ? "Kiválasztva ✓":"Ezt választom"){m.chooseThumbnail(u)};Button("Nagyítás"){NSWorkspace.shared.open(u)}}}.padding(6).background(m.image==u.path ? Color.green.opacity(0.13):Color.white,in:RoundedRectangle(cornerRadius:10))
    }}
   }else if thumbnails.candidates(version).isEmpty{Text("A kiválasztott verzióhoz még nincs három indexképváltozat.").font(.caption)}
   Divider()
   Text("2. A v\(version) feltöltési csomagja").font(.headline)
   Text("Első sor a cím, alatta a leírás és a fejezetek. Csak az azonos verziójú 4K videó és magyar felirat tölthető fel.")
   TextEditor(text:$m.draft).frame(height:165).padding(6).background(.white).onChange(of:m.draft){_,_ in m.approved=false}
   HStack{
    Button("Piszkozat mentése"){_=m.save()}
    Button("Indexkép…"){if let path=m.pick([.png,.jpeg]){m.chooseThumbnail(URL(fileURLWithPath:path))}}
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
  }.disabled(m.busy) .onAppear{if m.image.isEmpty{let saved=UserDefaults.standard.string(forKey:m.selectedKey);m.image=saved.flatMap{exists(URL(fileURLWithPath:$0)) ? $0:nil} ?? ExportFiles(version).thumbnail?.path ?? ""};if m.draft.isEmpty{m.draft=read(m.destination)};if m.channel.isEmpty{m.run("account")}}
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
