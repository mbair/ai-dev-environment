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
 func load(_ c:LegacyCut){
  metadata=(try? String(contentsOf:c.metadata,encoding:.utf8)) ?? ""
  imageData=(try? Data(contentsOf:c.thumbnail)) ?? Data()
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
  busy=true;ready=false;message=op=="upload" ? "Privát feltöltés folyamatban…":"Ellenőrzés folyamatban…"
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
    self.busy=false;self.message=reply?.message ?? "Nincs biztos eredmény. Kérj állapotfrissítést."
    if let id=reply?.channel{self.channel=id;self.name=reply?.name ?? ""}
    if let k=reply?.key{self.key=k}
    if let id=reply?.video{self.video=id}
    self.ready=reply?.ready==true
   }
  }
 }
}
struct ChannelDelivery:View {
 let cut:LegacyCut
 let root:URL
 @StateObject private var f=ChannelForm()
 var body:some View {
  VStack(alignment:.leading,spacing:10){
   HStack{
    Button("Google-kapcsolat ellenőrzése"){f.run("account",cut,root)}
    Text(f.channel.isEmpty ? "Csatorna még nincs ellenőrizve":f.name+" · "+f.channel).textSelection(.enabled)
    Spacer()
    Button("Csomag ellenőrzése"){f.load(cut);f.run("inspect",cut,root)}.disabled(f.channel.isEmpty)
   }
   if !f.message.isEmpty{HStack{if f.busy{ProgressView().controlSize(.small)};Text(f.message).textSelection(.enabled)}}
   HStack(alignment:.top,spacing:16){
    VStack(alignment:.leading){
     if let img=NSImage(data:f.imageData){Image(nsImage:img).resizable().scaledToFit().frame(width:245)}
     Text("v"+String(cut.id)+" · "+cut.final.lastPathComponent).bold()
     Text(cut.finalSrt.lastPathComponent)
     Text(cut.thumbnail.lastPathComponent)
    }
    ScrollView{Text(f.metadata).frame(maxWidth:.infinity,alignment:.leading).textSelection(.enabled)}.frame(height:190)
   }
   if !f.key.isEmpty{
    Button("Feltöltés állapotának ellenőrzése"){f.run("status",cut,root)}
    if f.video.isEmpty{
     ForEach(0..<3,id:\.self){i in
      Picker(["Gyerekeknek készült","Fizetett promóció","Valósághű módosított vagy szintetikus tartalom"][i],selection:$f.declarations[i]){
       Text("Nincs megadva").tag(0);Text("Igen").tag(1);Text("Nem").tag(2)
      }.pickerStyle(.segmented).onChange(of:f.declarations[i]){_,_ in f.rights=false}
     }
     Toggle("Ellenőriztem a jogokat, a csatornát és a teljes csomagot.",isOn:$f.rights)
     Button("Privát feltöltés…"){f.confirm="upload"}.disabled(!f.rights || f.declarations.contains(0))
    }else{
     Text("YouTube · "+f.video).textSelection(.enabled)
     if let url=URL(string:"https://studio.youtube.com/video/"+f.video+"/edit"){Link("Videó ellenőrzése a YouTube Studióban",destination:url)}
     ForEach(0..<5,id:\.self){i in Toggle(["4K lejátszás ellenőrizve","Szerzői jogok rendben","Hirdetőbarát minősítés ellenőrizve","Bevételszerzés ellenőrizve","Köztes hirdetések ellenőrizve"][i],isOn:$f.checks[i])}
     Button("Nyilvános közzététel…"){f.confirm="publish"}.disabled(!f.ready || f.checks.contains(false))
    }
   }
  }.disabled(f.busy).onAppear{f.load(cut)}
   .confirmationDialog(f.confirm=="upload" ? "Privát feltöltés ide: "+f.name+" · v"+String(cut.id)+"?" : "Nyilvános legyen? "+f.name+" · "+f.video,isPresented:Binding(get:{!f.confirm.isEmpty},set:{if !$0{f.confirm=""}}),titleVisibility:.visible){
    if f.confirm=="upload"{Button("Feltöltés csak privátként"){f.run("upload",cut,root)}}
    if f.confirm=="publish"{Button("Nyilvános közzététel",role:.destructive){f.run("publish",cut,root)}}
    Button("Mégsem",role:.cancel){}
   }
 }
}
