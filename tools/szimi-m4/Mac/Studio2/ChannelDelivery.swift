import SwiftUI
import CryptoKit
import Combine

private struct ChannelReply:Decodable {
 let message:String
 let channel:String?,name:String?,key:String?,video:String?,ready:Bool?
}
private final class ChannelForm:ObservableObject {
 @Published var channel=""; @Published var name=""; @Published var key=""; @Published var video=""; @Published var message=""; @Published var confirm=""
 @Published var busy=false; @Published var ready=false; @Published var rights=false
 @Published var declarations=[0,0,0]
 @Published var checks=Array(repeating:false,count:5)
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
 func run(_ op:String,_ c:LegacyCut,_ root:URL){
  guard !busy else{return}
  var d:[String:Any]=["action":op,"day":c.project.lastPathComponent,"version":c.id,"channel":channel,"metadata":metadata,"imageHash":SHA256.hash(data:imageData).map{String(format:"%02x",$0)}.joined(),"key":key,"video":video]
  if op=="account"{channel="";name="";video="";key="";checks=Array(repeating:false,count:5);rights=false;declarations=[0,0,0]}
  if op=="inspect"{key="";video="";rights=false;checks=Array(repeating:false,count:5)}
  if op=="upload"{
   guard !declarations.contains(0),rights,!key.isEmpty else{return}
   d["consent"]="private";d["rights"]=rights
   for (i,k) in ["kids","paid","synthetic"].enumerated(){d[k]=declarations[i]==1}
   rights=false
  }
  if op=="publish"{
   guard ready,!checks.contains(false),!video.isEmpty else{return}
   d["consent"]="public"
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
    self.ready=reply?.ready==true
    // A check can only lead to a read-only inspection. Neither consent is inferred.
    if op=="account",!self.channel.isEmpty {
     self.run("inspect",c,root)
    }else if op=="inspect",!self.key.isEmpty,self.video.isEmpty {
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
   action("Privát feltöltés…","lock.fill"){f.confirm="upload"}
    .disabled(!verified || !f.rights || answered != 3 || !missing.isEmpty)
   Text("A videó csak külön jóváhagyással válhat nyilvánossá.").font(.callout).foregroundStyle(.secondary)
    .fixedSize(horizontal:false,vertical:true)
  }
 }
 private var remote:some View {
  VStack(alignment:.leading,spacing:13){
   Button{f.run("status",cut,root)}label:{
    Label("YouTube-állapot ellenőrzése",systemImage:"arrow.triangle.2.circlepath")
   }
   if let url=URL(string:"https://studio.youtube.com/video/"+f.video+"/edit"){
    Link("Megnyitás a YouTube Studióban ↗",destination:url)
   }
   ForEach(0..<5,id:\.self){i in
    Toggle(["4K lejátszás ellenőrizve","Szerzői jogok rendben","Hirdetőbarát minősítés ellenőrizve","Bevételszerzés ellenőrizve","Köztes hirdetések ellenőrizve"][i],isOn:$f.checks[i])
   }
   action("Nyilvános közzététel…","paperplane"){f.confirm="publish"}
    .disabled(!f.ready || f.checks.contains(false) || !missing.isEmpty)
  }
 }
 private var panel:some View {
  VStack(alignment:.leading,spacing:16){
   checks
   Divider()
   if f.video.isEmpty {
    questions
    Divider()
    consent
   }else{remote}
   if verified && f.video.isEmpty {
    Button{f.run("status",cut,root)}label:{
     Label("Korábbi feltöltés keresése",systemImage:"arrow.triangle.2.circlepath")
    }.buttonStyle(.plain).foregroundStyle(rose).font(.callout)
   }
  }.disabled(f.busy).padding(18).frame(width:panelWidth,alignment:.leading)
   .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:16))
   .overlay{RoundedRectangle(cornerRadius:16).strokeBorder(StudioPalette.outline)}
   .accessibilityElement(children:.contain)
 }
 var body:some View {
  HStack(alignment:.top,spacing:16){
   PublishPreview(cut:cut,summary:summary,image:f.cover,metadata:f.preview,width:width-panelWidth-16,canEdit:!f.busy,edit:edit)
    .frame(maxWidth:.infinity).accessibilityElement(children:.contain)
   panel
  }.task{await f.load(cut,summary)}
   .confirmationDialog(f.confirm=="upload" ? "Privát feltöltés ide: "+f.name+" · v"+String(cut.id)+"?" : "Nyilvános legyen? "+f.name+" · "+f.video,isPresented:Binding(get:{!f.confirm.isEmpty},set:{if !$0{f.confirm=""}}),titleVisibility:.visible){
    if f.confirm=="upload"{Button("Feltöltés csak privátként"){f.run("upload",cut,root)}}
    if f.confirm=="publish"{Button("Nyilvános közzététel",role:.destructive){f.run("publish",cut,root)}}
    Button("Mégsem",role:.cancel){}
   }
 }
}
