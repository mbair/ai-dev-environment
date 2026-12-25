import SwiftUI
import CryptoKit
import Combine

private struct ChannelReply:Decodable {
 let message:String
 let resume:Bool?
 let visibility:String?,scheduled:String?
 let channel:String?,name:String?,key:String?,video:String?,ready:Bool?
}
private final class ChannelForm:ObservableObject {
 @Published var timed=false
 @Published var date=Date().addingTimeInterval(3600)
 @Published var ticket:ReleaseDelay?
 @Published var seconds=30
 @Published var stopID=""
 @Published var controlNote=""
 @Published var visibility=""; @Published var scheduled=""
 var withdrawable:Bool{!scheduled.isEmpty || ["public","unlisted"].contains(visibility)}
 @Published var channel=""; @Published var name=""; @Published var key=""; @Published var video=""; @Published var message=""; @Published var confirm=""
 @Published var resume=false
 @Published var busy=false; @Published var ready=false; @Published var rights=false
 @Published var declarations=[0,0,0]
 @Published var checks=YouTubeReview.empty
 var review:YouTubeReview?{YouTubeReview(channel:channel,key:key,video:video)}
 var refreshOnReturn=false
 func openReview(_ url:URL){
  guard !busy,review != nil else{return}
  refreshOnReturn=true
  if !NSWorkspace.shared.open(url){refreshOnReturn=false;message="Nem sikerült megnyitni a videót."}
 }
 func setCheck(_ index:Int,_ value:Bool){
  guard ready,!busy,let review else{return}
  checks[index]=value
  review.save(checks)
 }
 @Published var metadata=""; @Published var imageData=Data()
 @Published var preview=PublishMetadata("")
 @Published var cover:NSImage?
 @Published var showChannel=false
 @Published var running=""
 @Published var loadingImage=true
 @MainActor func load(_ c:LegacyCut,_ summary:HaulProgress?) async {
  metadata=summary?.sheet?.text ?? ""
  preview=PublishMetadata(metadata)
  let data=await Task.detached{(try? Data(contentsOf:c.thumbnail)) ?? Data()}.value
  guard !Task.isCancelled else{return}
  imageData=data
  cover=NSImage(data:data)
  loadingImage=false
 }
 func run(_ op:String,_ c:LegacyCut,_ root:URL,when:Int?=nil){
  guard !busy else{return}
  var d:[String:Any]=["action":op,"day":c.project.lastPathComponent,"version":c.id,"channel":channel,"metadata":metadata,"imageHash":SHA256.hash(data:imageData).map{String(format:"%02x",$0)}.joined(),"key":key,"video":video]
  if op=="account"{resume=false;channel="";name="";video="";key="";checks=Array(repeating:false,count:5);rights=false;declarations=[0,0,0]}
  if op=="inspect"{key="";video="";rights=false;checks=Array(repeating:false,count:5)}
  if op=="upload"{
   guard !declarations.contains(0),rights,!key.isEmpty else{return}
   d["consent"]="private";d["rights"]=rights
   for (i,k) in ["kids","paid","synthetic"].enumerated(){d[k]=declarations[i]==1}
   rights=false
   Task { @MainActor in if !UploadMonitor.shared.notifications {UploadMonitor.shared.enable()} }
  }
  if ["account","inspect","status"].contains(op){visibility="";scheduled=""}
  if op=="retract"{
   guard withdrawable,!video.isEmpty else{return}
   d["consent"]="private-again"
  }
  if op=="publish" || op=="schedule"{
   guard ready,!checks.contains(false),let review,review.load()==checks else{return}
   d["consent"]=op=="publish" ? "public":"scheduled"
   if op=="schedule"{guard let when else{return};d["when"]=when}
   for (i,k) in ["playback","copyright","suitable","ads","midroll"].enumerated(){d[k]=checks[i]}
  }
  guard let payload=try? JSONSerialization.data(withJSONObject:d) else{return}
  busy=true;ready=false;running=op;message=""
  DispatchQueue.global(qos:.userInitiated).async{
   let proc=Process(),input=Pipe(),output=Pipe()
   proc.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
   proc.arguments=["-i",root.appendingPathComponent(".local/tools/venv/bin/python").path,"-I",root.appendingPathComponent("Mac/Studio2/channel_delivery.py").path]
   proc.standardInput=input;proc.standardOutput=output;proc.standardError=FileHandle.nullDevice
   var result:ChannelReply?
   do{
    try proc.run()
    try input.fileHandleForWriting.write(contentsOf:payload)
    try input.fileHandleForWriting.close()
    let data=output.fileHandleForReading.readDataToEndOfFile()
    proc.waitUntilExit()
    result=try JSONDecoder().decode(ChannelReply.self,from:data)
   }catch{try? input.fileHandleForWriting.close()}
   let reply=result
   DispatchQueue.main.async{
    self.busy=false;self.running="";self.message=reply?.message ?? "Nincs biztos eredmény. Kérj állapotfrissítést."
    if let id=reply?.channel{self.channel=id;self.name=reply?.name ?? ""}
    if let k=reply?.key{self.key=k}
    if let id=reply?.video{self.video=id}
    self.ready=op=="status" && reply?.ready==true && self.review != nil
    if op=="status" {
     self.visibility=reply?.visibility ?? ""
     self.scheduled=reply?.scheduled ?? ""
     self.checks=self.ready ? (self.review?.load() ?? YouTubeReview.empty):YouTubeReview.empty
     if self.ready {self.message="Privát · videó feldolgozva · magyar felirat kész"}
    }
    if op=="inspect"{self.resume=reply?.resume==true}
    if op=="upload"{
     UploadMonitor.shared.refresh()
     if !UploadMonitor.shared.active {self.key=""}
    }
    // A check can only lead to a read-only inspection. Neither consent is inferred.
    if (op=="inspect" || (["publish","schedule","retract"].contains(op) && reply?.video != nil)),!self.video.isEmpty,!self.key.isEmpty {
     self.run("status",c,root)
    }else if op=="account",!self.channel.isEmpty {
     self.run("inspect",c,root)
    }else if op=="inspect",!self.key.isEmpty,self.video.isEmpty,!self.resume {
     self.message=""
    }
   }
  }
 }
}

struct ChannelDelivery:View {
 let cut:LegacyCut
 let root:URL
 let summary:HaulProgress?
 let width:CGFloat
 let edit:(Bool)->Void
 @StateObject private var f=ChannelForm()
 @ObservedObject private var monitor=UploadMonitor.shared
 private let rose=StudioPalette.rose
 private let green=Color(red:0.11,green:0.43,blue:0.31)
 private var panelWidth:CGFloat{min(440,max(350,width*0.345))}
 private var answered:Int{f.declarations.filter{$0 != 0}.count}
 private var verified:Bool{!f.key.isEmpty && !f.channel.isEmpty}
 private var missing:[String] {
  guard let summary else{return []}
  return [(!summary.final,"4K60 videó"),(!summary.finalSubtitles,"magyar felirat"),
          (f.cover==nil,"indexkép"),(f.preview.title.isEmpty,"adatlap")].compactMap{$0.0 ? $0.1:nil}
 }
 private var working:String {
  switch f.running{
  case "account":return "Csatorna ellenőrzése…"
  case "inspect":return "Videó és fájlok ellenőrzése…"
  case "upload":return "Privát feltöltés folyamatban…"
  case "publish":return "Közzététel folyamatban…"
  default:return "Állapot lekérdezése…"
  }
 }
 private func status(_ icon:String,_ title:String,_ detail:String,good:Bool)->some View {
  HStack(spacing:11){
   Image(systemName:icon).font(.system(size:16,weight:.medium))
    .foregroundStyle(good ? green:rose).frame(width:34,height:34)
    .background(good ? green.opacity(0.10):StudioPalette.secondarySurface,in:Circle())
   VStack(alignment:.leading,spacing:2){
    Text(title).font(.body.weight(.semibold))
    Text(detail).font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
   }
   Spacer(minLength:0)
   if good{Image(systemName:"checkmark.circle.fill").foregroundStyle(green).accessibilityLabel("Ellenőrizve")}
  }
 }
 private var checks:some View {
  VStack(alignment:.leading,spacing:13){
   HStack{
    Text(f.video.isEmpty ? "Feltöltés a YouTube-ra":"Közzététel a YouTube-on").font(.system(size:18,weight:.bold,design:.serif))
    Spacer()
    if verified{
     Button{f.run("account",cut,root)}label:{Image(systemName:"arrow.clockwise")}
      .buttonStyle(.borderless).accessibilityLabel("Újraellenőrzés")
      .help("Csatorna és fájlok újraellenőrzése a válaszok törlésével")
    }
   }
   if f.channel.isEmpty {
    status("person.crop.circle","YouTube-csatorna","A mentett Google-fiókból",good:false)
   }else{
    Button{f.showChannel=true}label:{
     status("person.crop.circle",f.name.isEmpty ? "YouTube-csatorna":f.name,"Csatorna ellenőrizve",good:true)
      .contentShape(Rectangle())
    }.buttonStyle(.plain).help("Csatornaazonosító megtekintése")
     .popover(isPresented:$f.showChannel){
      VStack(alignment:.leading,spacing:8){
       Text("YouTube-csatorna azonosítója").font(.headline)
       Text(f.channel).textSelection(.enabled).monospaced()
      }.padding(16)
     }
   }
   status("shippingbox",verified ? "A v\(cut.id) csomag rendben":"Feltöltési csomag · v\(cut.id)",
    "Videó, magyar felirat, indexkép és adatlap",good:verified)
   if f.busy {
    HStack{ProgressView().controlSize(.small);Text(working).font(.callout)}
   }else if !f.message.isEmpty{
    Label(f.message,systemImage:"info.circle").font(.callout).fixedSize(horizontal:false,vertical:true).textSelection(.enabled)
   }
   if summary == nil || f.loadingImage {
    Text("Helyi fájlok keresése…").foregroundStyle(.secondary)
   }else if let summary,summary.sheet == nil {
    Label(summary.metadataIssue ?? "Az adatlap nem olvasható.",systemImage:"exclamationmark.triangle").foregroundStyle(rose)
   }else if !missing.isEmpty{
    Label("Pótold vagy javítsd a következőket – "+missing.joined(separator:", "),systemImage:"exclamationmark.triangle")
     .font(.callout.weight(.medium)).foregroundStyle(rose).fixedSize(horizontal:false,vertical:true)
   }else if let issue=summary?.metadataIssue{
    Label(issue,systemImage:"exclamationmark.circle").foregroundStyle(rose)
    Button("Adatlap javítása"){edit(false)}
   }else if !verified && !f.busy{
    action("Csatorna és csomag ellenőrzése","checkmark.shield"){f.run("account",cut,root)}
    Text("Az ellenőrzés nem tölt fel fájlt.").font(.callout).foregroundStyle(.secondary)
   }
  }
 }
 private func action(_ text:String,_ icon:String,perform:@escaping ()->Void)->some View {
  Button(action:perform){Label(text,systemImage:icon).font(.body.weight(.semibold)).frame(maxWidth:.infinity)}
   .controlSize(.large).buttonStyle(.borderedProminent).tint(rose)
 }
 private var questions:some View {
  VStack(alignment:.leading,spacing:13){
   HStack{
    Text("Nyilatkozatok").font(.headline)
    Spacer()
    Text("\(answered) / 3").font(.callout.bold()).monospacedDigit().foregroundStyle(answered==3 ? green:rose)
   }
   if verified {
    HStack(spacing:5){
     ForEach(0..<3,id:\.self){i in
      Capsule().fill(i<answered ? green:StudioPalette.quietRose).frame(height:4)
     }
    }.accessibilityHidden(true)
   }
   ForEach(0..<3,id:\.self){i in
    let label=["Gyerekeknek készült a videó?","Van benne fizetett promóció?","Van benne valósághű, módosított vagy szintetikus tartalom?"][i]
    HStack(spacing:10){
     Text(label).frame(maxWidth:.infinity,alignment:.leading).fixedSize(horizontal:false,vertical:true)
     HStack(spacing:4){
      ForEach(1...2,id:\.self){answer in
       let selected=f.declarations[i]==answer
       let text=answer==1 ? "Igen":"Nem"
       Button{f.declarations[i]=selected ? 0:answer;f.rights=false}label:{
        Text(text).font(.callout.weight(.medium)).frame(width:48,height:28)
         .foregroundStyle(selected ? .white:rose)
         .background(selected ? rose:StudioPalette.secondarySurface,in:RoundedRectangle(cornerRadius:7))
         .contentShape(Rectangle())
       }.buttonStyle(.plain).accessibilityLabel(label+" · "+text)
        .accessibilityAddTraits(selected ? .isSelected:[])
      }
     }
    }
   }
  }.disabled(!verified)
 }
 private var consent:some View {
  VStack(alignment:.leading,spacing:12){
   Toggle("Ellenőriztem a jogokat, a csatornát és a teljes csomagot.",isOn:$f.rights)
    .toggleStyle(.checkbox).fixedSize(horizontal:false,vertical:true).disabled(!verified || answered != 3)
   action(f.resume ? "Privát feltöltés folytatása…":"Privát feltöltés…","lock.fill"){f.confirm="upload"}
    .disabled(!verified || !f.rights || answered != 3 || !missing.isEmpty)
   Text("A videó csak külön jóváhagyással válhat nyilvánossá.").font(.callout).foregroundStyle(.secondary)
    .fixedSize(horizontal:false,vertical:true)
  }
 }
 private var dateLabel:String{StudioDate.display(f.date)+" · "+TimeZone.current.identifier}
 private func begin(_ later:Bool){
  guard f.ticket==nil,f.ready,!monitor.active,!f.busy else{return}
  f.seconds=30
  f.ticket=ReleaseDelay(key:f.key,video:f.video,when:later ? Int(f.date.timeIntervalSince1970):nil,start:ProcessInfo.processInfo.systemUptime)
 }
 @MainActor private func tick() async {
  guard let t=f.ticket else{return}
  while !Task.isCancelled,f.ticket?.id==t.id {
   let now=ProcessInfo.processInfo.systemUptime
   f.seconds=t.remaining(now)
   if f.seconds==0 {
    f.ticket=nil
    guard t.valid(now,key:f.key,video:f.video),NSApp.isActive,f.ready,!monitor.active,missing.isEmpty else{return}
    f.run(t.when==nil ? "publish":"schedule",cut,root,when:t.when)
    return
   }
   do {try await Task.sleep(nanoseconds:200_000_000)} catch{return}
  }
 }
 private var dialogTitle:String {
  let target=f.name+" · v"+String(cut.id)+" · "+f.video
  switch f.confirm {
  case "upload":return "Privát feltöltés · "+target
  case "stop":return "Leállítod a feltöltést? A már átvitt adatokat nem töröljük."
  case "retract":return "Privát legyen időzítés nélkül? "+target
  case "schedule":return "Nyilvános lesz ekkor · "+dateLabel+" · "+target
  default:return "Nyilvános legyen 30 másodperc múlva? "+target
  }
 }
 private func control(_ op:String,_ id:String){
  guard monitor.active,monitor.value?.transferID==id,!id.isEmpty else{return}
  do {
   let url=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/Szimi Studio/YouTube/transfer-control.json")
   try JSONEncoder().encode(["command":op,"transferID":id]).write(to:url,options:.atomic)
   f.controlNote="Kérés elküldve · a folyamatban lévő rész még befejeződhet."
  }catch{f.controlNote="A kérés mentése sikertelen. Próbáld újra."}
 }
 private var remote:some View {
  VStack(alignment:.leading,spacing:13){
   Button{f.run("status",cut,root)}label:{
    Label("YouTube-állapot ellenőrzése",systemImage:"arrow.triangle.2.circlepath")
   }
   if f.visibility=="public" {
    Button("Projekt lezárása…"){NotificationCenter.default.post(name:Notification.Name("Studio2.finishProject"),object:nil)}
   }
   if f.withdrawable {
    if let target=ISO8601DateFormatter().date(from:f.scheduled){Text("Időzítve · "+StudioDate.display(target))}
    Button(f.scheduled.isEmpty ? "Visszaállítás privátra…":"Időzítés visszavonása…"){f.confirm="retract"}
   }else{
   if let review=f.review {
    HStack {
     Text("Kézi ellenőrzés").font(.headline)
     Spacer()
     Text("\(f.checks.filter{$0}.count) / 5").monospacedDigit()
    }
    ForEach(YouTubeReview.labels.indices,id:\.self){i in
     HStack {
      Toggle(YouTubeReview.labels[i],isOn:Binding(get:{f.checks[i]},set:{f.setCheck(i,$0)}))
       .toggleStyle(.checkbox).disabled(!f.ready)
      Spacer()
      if [0,1,2].contains(i){
       Button(i==0 ? "Lejátszó ↗":i==1 ? "Jogok ↗":"Hirdetések ↗"){
        f.openReview(i==0 ? review.watch:i==1 ? review.claims:review.ads)
       }.buttonStyle(.borderless).foregroundStyle(rose)
      }
     }
    }
    Text("Visszatéréskor frissítjük a videó és a felirat állapotát. A pipákat 24 óráig megőrizzük. Ellenőrzés alatt hagyd üresen a bevételszerzést.").font(.caption).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
    Link("Videó adatai ↗",destination:URL(string:"https://studio.youtube.com/video/"+review.video+"/edit")!)
   }
   Toggle("Időzített közzététel",isOn:$f.timed)
   if f.timed {
    DatePicker("Közzététel",selection:$f.date,in:Date().addingTimeInterval(120)...,displayedComponents:[.date,.hourAndMinute]).environment(\.locale,StudioDate.locale)
    Text(TimeZone.current.identifier+" · Legalább 2 perccel későbbi időpontot válassz.").font(.caption)
   }
   action(f.timed ? "Időzítés…":"Nyilvános közzététel…","paperplane"){f.confirm=f.timed ? "schedule":"publish"}
    .disabled(f.timed && f.date.timeIntervalSinceNow<120)
    .disabled(!f.ready || f.checks.contains(false) || !missing.isEmpty)
  }
 }
 }
 private var panel:some View {
  VStack(alignment:.leading,spacing:16){
   if let t=f.ticket {
    Text(t.when==nil ? "Nyilvános közzététel":"Időzítés elküldése · "+dateLabel).font(.headline)
    ProgressView(value:Double(f.seconds),total:30)
    Text(String(f.seconds)+" mp van hátra").monospacedDigit()
    Button("Mégsem · maradjon privát"){f.ticket=nil}.buttonStyle(.borderedProminent).tint(rose)
   }else if monitor.active,let job=monitor.value{
    TransferCard(job:job)
    if let id=job.transferID,["check","video","paused","retry","thumbnail","caption"].contains(job.phase){
     HStack {
      Button(job.phase=="paused" ? "Folytatás":"Szünet"){control(job.phase=="paused" ? "run":"pause",id)}
      Button("Leállítás…"){f.stopID=id;f.confirm="stop"}
     }
     Text(f.controlNote).font(.caption).onChange(of:job.phase){_,_ in f.controlNote=""}
    }
   }else{
   if let job=monitor.value,job.day==cut.project.lastPathComponent,job.version==cut.id,
      (f.key.isEmpty || f.key==job.key),f.video.isEmpty {
    Label(monitor.interrupted ? "A háttérfolyamat leállt. Ellenőrizd újra a csomagot.":job.message,systemImage:"clock.arrow.circlepath")
     .font(.callout).fixedSize(horizontal:false,vertical:true)
   }
   checks
   if !monitor.notifications {
    Button("Értesítést kérek a feltöltés végén"){monitor.enable()}.buttonStyle(.plain).foregroundStyle(rose)
   }else{
    Button("Próbaértesítés küldése"){monitor.testAlert()}.buttonStyle(.plain).foregroundStyle(rose).disabled(monitor.testing)
   }
   if !monitor.permissionNote.isEmpty {Text(monitor.permissionNote).font(.caption)}
   Divider()
   if f.video.isEmpty {
    if !verified {
     Text("Először privátként töltjük fel. A nyilvános megjelenéshez külön jóváhagyás kell.").font(.callout).foregroundStyle(.secondary)
    }
    questions
    Divider()
    consent
   }else{remote}
   if verified && f.video.isEmpty {
    Button{f.run("status",cut,root)}label:{
     Label("Korábbi feltöltés keresése",systemImage:"arrow.triangle.2.circlepath")
    }.buttonStyle(.plain).foregroundStyle(rose).font(.callout)
   }
   }
  }.disabled(f.busy).padding(18).frame(width:panelWidth,alignment:.leading)
   .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:16))
   .overlay{RoundedRectangle(cornerRadius:16).strokeBorder(StudioPalette.outline)}
   .accessibilityElement(children:.contain)
 }
 var body:some View {
  HStack(alignment:.top,spacing:16){
   PublishPreview(cut:cut,summary:summary,image:f.cover,metadata:f.preview,width:width-panelWidth-16,canEdit:f.ticket==nil && !f.busy && !monitor.active,edit:edit)
    .frame(maxWidth:.infinity).accessibilityElement(children:.contain)
   panel
  }.task{await f.load(cut,summary)}
   .onReceive(NotificationCenter.default.publisher(for:NSApplication.didBecomeActiveNotification)){_ in
    if f.refreshOnReturn && !f.busy && !monitor.active && f.review != nil {
     f.refreshOnReturn=false
     f.run("status",cut,root)
    }
   }
   .onChange(of:monitor.active){old,new in
    if old && !new,let job=monitor.value,job.day==cut.project.lastPathComponent,job.version==cut.id,!f.busy {
     f.run("account",cut,root)
    }
   }
   .task(id:f.ticket?.id){await tick()}
   .onDisappear{f.ticket=nil}
   .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)){_ in f.ticket=nil}
   .onReceive(NSWorkspace.shared.notificationCenter.publisher(for:NSWorkspace.willSleepNotification)){_ in f.ticket=nil}
   .confirmationDialog(dialogTitle,isPresented:Binding(get:{!f.confirm.isEmpty},set:{if !$0{f.confirm=""}}),titleVisibility:.visible){
    if f.confirm=="upload"{Button("Feltöltés csak privátként"){f.run("upload",cut,root)}}
    if f.confirm=="publish"{Button("Nyilvános közzététel",role:.destructive){begin(false)}}
    if f.confirm=="schedule"{Button("Időzítés 30 mp múlva"){begin(true)}}
    if f.confirm=="retract"{Button("Legyen privát"){f.run("retract",cut,root)}}
    if f.confirm=="stop"{Button("Feltöltés leállítása",role:.destructive){control("stop",f.stopID)}}
    Button("Mégsem",role:.cancel){}
   }
 }
}

import UserNotifications

struct UploadSnapshot:Decodable,Equatable {
 let transferID:String?
 let day,key,phase,message:String
 let version:Int
 let active:Bool
 let sent,total,speed,updated:Double
 var fraction:Double {total>0 ? min(1,max(0,sent/total)):0}
 var percent:String {String(Int(fraction*100))+"%"}
 var rate:String {
  guard speed>0,phase=="video",sent<total else{return ""}
  let left=min(864000,(total-sent)/speed)
  return String(format:"%.1f Mbit/s · kb. %d:%02d van hátra",speed*8/1e6,Int(left)/60,Int(left)%60)
 }
 var amounts:String {String(format:"%.2f / %.2f GB",sent/1e9,total/1e9)}
}

struct TransferBanner:View {
 @ObservedObject private var monitor=UploadMonitor.shared
 var body:some View {
  if let n=monitor.notice,let job=monitor.value {
   HStack(spacing:10){
    Image(systemName:n.success ? "checkmark.circle.fill":"exclamationmark.circle.fill")
     .foregroundStyle(n.success ? Color(red:0.09,green:0.41,blue:0.26):Color.brown).font(.title2)
    VStack(alignment:.leading,spacing:2){
     Text(n.title+" · "+StudioDate.day(job.day)+" · v"+String(job.version)).font(.headline)
     Text(n.detail).font(.callout).fixedSize(horizontal:false,vertical:true)
    }
    Spacer()
    Button("Rendben"){monitor.dismissNotice()}.help("Értesítés bezárása")
   }.padding(.horizontal,18).padding(.vertical,8)
    .background((n.success ? Color.green:Color.orange).opacity(0.10))
   Divider()
  }
 }
}

@MainActor final class UploadMonitor:NSObject,ObservableObject,UNUserNotificationCenterDelegate {
 @Published private(set) var notice:TransferNotice?
 private let seen="studio.transfer.dismissed"
 nonisolated func userNotificationCenter(_ center:UNUserNotificationCenter,willPresent notification:UNNotification,withCompletionHandler completionHandler:@escaping (UNNotificationPresentationOptions)->Void){
  completionHandler([.banner,.sound,.list])
 }
 func dismissNotice(){
  guard let notice else{return}
  UserDefaults.standard.set(notice.id,forKey:seen)
  self.notice=nil
  if !active{NSApp.dockTile.badgeLabel=nil}
 }

 static let shared=UploadMonitor()
 @Published private(set) var value:UploadSnapshot?
 @Published private(set) var interrupted=false
 @Published var notifications=false
 @Published var permissionNote=""
 private var timer:Timer?
 private var item:NSStatusItem?
 private let dir=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/Szimi Studio/YouTube")
 var active:Bool{value?.active==true && !interrupted}
 func start(_ root:URL){
  guard timer==nil else{return}
  UNUserNotificationCenter.current().delegate=self
  refresh()
  if interrupted {
   let proc=Process()
   proc.executableURL=root.appendingPathComponent(".local/tools/venv/bin/python")
   proc.arguments=["-I",root.appendingPathComponent("Mac/Studio2/channel_delivery.py").path,"--recover"]
   proc.standardOutput=FileHandle.nullDevice
   proc.standardError=FileHandle.nullDevice
   try? proc.run()
  }
  timer=Timer.scheduledTimer(withTimeInterval:1,repeats:true){[weak self] _ in
   Task{@MainActor in self?.refresh()}
  }
  readPermission()
  NotificationCenter.default.addObserver(self,selector:#selector(readPermission),name:NSApplication.didBecomeActiveNotification,object:nil)
 }
 @objc private func readPermission(){
  UNUserNotificationCenter.current().getNotificationSettings { settings in
   DispatchQueue.main.async{self.notifications=settings.authorizationStatus == .authorized}
  }
 }
 @Published var testing=false
 func testAlert(){
  guard !testing else{return}
  testing=true
  permissionNote="Próbaértesítés ellenőrzése…"
  Task {
   defer{testing=false}
   let center=UNUserNotificationCenter.current()
   let settings=await center.notificationSettings()
   guard settings.authorizationStatus == .authorized else{
    notifications=false
    permissionNote="Engedélyezd az értesítéseket a Rendszerbeállításokban."
    return
   }
   let content=UNMutableNotificationContent()
   content.title="Szimi Studio 2 · Próbaértesítés"
   content.body="Itt kapsz majd jelzést a feltöltés befejezésekor."
   content.sound = .default
   let id="studio-test-"+UUID().uuidString
   do{
    try await center.add(UNNotificationRequest(identifier:id,content:content,trigger:nil))
    for _ in 0..<10 {
     try await Task.sleep(nanoseconds:350_000_000)
     let alerts=await center.deliveredNotifications()
     if alerts.contains(where:{$0.request.identifier==id}){
      permissionNote="A próbaértesítés megérkezett az Értesítési központba."
      return
     }
    }
    permissionNote="A macOS átvette a kérést. A megjelenítést nem sikerült igazolni."
   }catch{permissionNote="A próbaértesítés küldése sikertelen."}
  }
 }
 func enable(){
  UNUserNotificationCenter.current().requestAuthorization(options:[.alert,.sound]) { allowed,_ in
   DispatchQueue.main.async{
    self.notifications=allowed
    self.permissionNote=allowed ? "":"Az értesítéseket a Mac rendszerbeállításaiban engedélyezheted."
   }
  }
 }
 func refresh(){
  guard let data=try? Data(contentsOf:dir.appendingPathComponent("transfer.json")),
        let next=try? JSONDecoder().decode(UploadSnapshot.self,from:data) else{return}
  var lost=false
  if next.active {
   let fd=Darwin.open(dir.appendingPathComponent("transfer.lock").path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK)
   if fd>=0 {
    lost=flock(fd,LOCK_SH|LOCK_NB)==0
    Darwin.close(fd)
   }else{lost=errno==ENOENT}
  }
  guard value != next || interrupted != lost else{return}
  let live=value != nil
  interrupted=lost
  value=next
  let label=next.phase=="video" ? next.percent : (next.phase=="retry" ? "↻":"…")
  let n=TransferNotice(phase:next.phase,active:next.active,lost:lost,token:next.transferID ?? next.key,updated:next.updated,message:next.message)
  notice=n?.id==UserDefaults.standard.string(forKey:seen) ? nil:n
  NSApp.dockTile.badgeLabel=active && notice==nil ? label:notice.map{$0.success ? "✓":"!"}
  if live,let notice {
   let c=UNMutableNotificationContent()
   c.title=notice.title+" · v"+String(next.version)
   c.body=notice.detail
   c.sound = .default
   UNUserNotificationCenter.current().add(UNNotificationRequest(identifier:"studio-transfer",content:c,trigger:nil)){error in
    if error != nil {DispatchQueue.main.async{self.permissionNote="A rendszerértesítés nem sikerült. A Studio jelzése megmarad."}}
   }
  }
  if active {
   if item==nil{item=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)}
   item?.button?.title=" ↑ "+label
   item?.button?.toolTip=next.message+" "+next.rate
   let menu=NSMenu()
   for title in [StudioDate.day(next.day)+" · v"+String(next.version),next.message,next.amounts,next.rate] where !title.isEmpty {
    menu.addItem(withTitle:title,action:nil,keyEquivalent:"")
   }
   item?.menu=menu
  }else{
   if let current=item{NSStatusBar.system.removeStatusItem(current);item=nil}

  }
 }
}

private struct TransferCard:View {
 let job:UploadSnapshot
 var body:some View {
  VStack(alignment:.leading,spacing:9){
   Label("Privát feltöltés · "+StudioDate.day(job.day)+" · v"+String(job.version),systemImage:"lock.fill").font(.headline)
   Text(job.message).fixedSize(horizontal:false,vertical:true)
   if job.total>0 {
    ProgressView(value:job.fraction).tint(StudioPalette.rose)
    HStack{Text(job.amounts);Spacer();Text(job.percent).bold()}.monospacedDigit()
    if !job.rate.isEmpty{Text(job.rate).font(.callout).monospacedDigit()}
   }else{ProgressView().controlSize(.small)}
   Text("Az ablak bezárható. A Mac fedelét hagyd nyitva.").font(.callout).foregroundStyle(.secondary)
  }.padding(12).background(StudioPalette.quietRose,in:RoundedRectangle(cornerRadius:12))
 }
}
