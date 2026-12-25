import SwiftUI
import AppKit

private struct ShelfRow:Decodable,Identifiable {
 let id,title,folder,image,stamp,state,video,archive:String
 let bytes,clean:Int64
 let version:Int
 let cache:[String]
 var closed:Bool{id.hasPrefix("closed:")}
 var date:String{URL(fileURLWithPath:folder).lastPathComponent.prefix(10).description}
 var size:String{ByteCountFormatter.string(fromByteCount:bytes,countStyle:.file)}
 var savings:String{ByteCountFormatter.string(fromByteCount:clean,countStyle:.file)}
}
private struct ShelfReply:Decodable {
 let rows:[ShelfRow]?
 let online,paid:Bool?
 let message,error,video:String?
}
@MainActor private final class ShelfStore:ObservableObject {
 @Published var rows=[ShelfRow]()
 @Published var selection=""
 @Published var online=false
 @Published var paid=false
 @Published var busy=false
 @Published var result=""
 @Published var verified=""
 @Published var policy="haul"
 @Published var choice="keep"
 @Published var pending=""
 @Published var search=""
 var row:ShelfRow?{rows.first{$0.id==selection}}
 func select(_ id:String){
  selection=id;paid=false;verified="";choice="keep";policy="haul";result="";pending=""
 }
 func run(_ op:String,_ root:URL,_ base:URL,_ studio:StudioModel){
  guard !busy else{return}
  let old=row
  var request=["op":op]
  if op != "list" && op != "probe" {
   guard let old,!old.closed else{return}
   request["id"]=old.id;request["stamp"]=old.stamp
   if op != "check" {
    guard !studio.isWorking,!UploadMonitor.shared.active else{result="Várd meg a futó feladat végét.";return}
    request["title"]=old.title;request["confirm"]=op;request["video"]=verified;request["policy"]=policy
   }
  }
  guard let payload=try? JSONEncoder().encode(request) else{return}
  busy=true;pending=""
  if op != "list"{result=""}
  Task {
   let reply=await Task.detached(priority:.utility){ () -> ShelfReply? in
    let proc=Process(),input=Pipe(),output=Pipe()
    proc.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
    proc.arguments=["-i",root.appendingPathComponent(".local/tools/venv/bin/python").path,"-I",root.appendingPathComponent("Mac/Studio2/project_storage.py").path,base.path]
    proc.standardInput=input;proc.standardOutput=output;proc.standardError=FileHandle.nullDevice
    do{
     try proc.run()
     try input.fileHandleForWriting.write(contentsOf:payload)
     try input.fileHandleForWriting.close()
     let data=output.fileHandleForReading.readDataToEndOfFile()
     proc.waitUntilExit()
     return try JSONDecoder().decode(ShelfReply.self,from:data)
    }catch{try? input.fileHandleForWriting.close();return nil}
   }.value
   busy=false;verified="";choice="keep"
   guard let reply else{result="A tárhelykezelő nem válaszolt. Frissítsd a listát.";return}
   if let error=reply.error{result=error;return}
   if let list=reply.rows{
    rows=list;online=reply.online==true
    if row==nil{
     let current=studio.legacyURL.map{"haul:"+$0.lastPathComponent} ?? "local:"+(studio.selected ?? "")
     selection=list.first{$0.id==current}?.id ?? list.first?.id ?? ""
    }
    if let msg=reply.message,!msg.isEmpty{result=msg}
    return
   }
   result=reply.message ?? ""
   if op=="probe"{return}
   if op=="check"{
    verified=reply.video ?? "";paid=reply.paid==true;policy=paid ? "sponsor":"haul"
    if paid{choice="full"}
    return
   }
   if op=="discard",let old,old.id=="local:"+(studio.selected ?? ""){
    studio.stop();studio.selected=nil;studio.restoreSources();studio.stage = .sources
   }
   if ["close","full","final"].contains(op),studio.legacyURL?.path==old?.folder{
    studio.stop();studio.cut=nil;studio.cuts=[];studio.haul=nil;studio.legacyURL=nil;studio.stage = .sources
   }
   studio.refresh()
   run("list",root,base,studio)
  }
 }
}

struct ProjectShelf:View {
 @ObservedObject var studio:StudioModel
 let root,base:URL
 @StateObject private var s=ShelfStore()
 private var rose:Color{StudioPalette.rose}
 private func send(_ op:String){s.run(op,root,base,studio)}
 private var sidebar:some View {
  VStack(spacing:8){
   TextField("Keresés név vagy dátum szerint",text:$s.search).textFieldStyle(.roundedBorder)
   ScrollView {
    LazyVStack(spacing:5){
     ForEach(s.rows.filter{s.search.isEmpty || ($0.title+" "+$0.date).localizedCaseInsensitiveContains(s.search)}){r in
      Button{ s.select(r.id) }label:{
       HStack {
        Image(systemName:r.closed ? "archivebox":(r.version>0 ? "film":"folder"))
        VStack(alignment:.leading,spacing:4){
         Text(r.title).fontWeight(.semibold).lineLimit(2)
         Text(r.date+" · "+r.size).font(.caption).opacity(0.85)
        }
        Spacer()
       }.padding(10).frame(maxWidth:.infinity,alignment:.leading).contentShape(Rectangle())
        .foregroundStyle(s.selection==r.id ? Color.white:Color.primary)
        .background(s.selection==r.id ? rose:StudioPalette.paper,in:RoundedRectangle(cornerRadius:10))
      }.buttonStyle(.plain)
     }
    }
   }
  }.frame(width:255)
 }
 @ViewBuilder private func detail(_ r:ShelfRow)->some View {
  HStack(spacing:14){
   if !r.image.isEmpty,let img=NSImage(contentsOfFile:r.image){
    Image(nsImage:img).resizable().scaledToFit().frame(width:150).clipShape(RoundedRectangle(cornerRadius:8))
   }
   VStack(alignment:.leading,spacing:5){
    Text(r.title).font(.headline)
    Text(s.verified.isEmpty ? r.state:"Nyilvános · v"+String(r.version)).foregroundStyle(.secondary)
    Text(r.size+" a Macen").bold()
   }
  }
  HStack {
   Button("Mappa megnyitása"){NSWorkspace.shared.open(URL(fileURLWithPath:r.folder))}
   if r.closed {
    if let link=URL(string:"https://www.youtube.com/watch?v="+r.video){Link("YouTube ↗",destination:link)}
    if !r.archive.isEmpty{Button("Archívum"){NSWorkspace.shared.open(URL(fileURLWithPath:r.archive))}.disabled(!s.online)}
   }else{
    Button("Projekt megnyitása"){
     studio.managing=false
     if r.id.hasPrefix("haul:"){studio.openLegacy(URL(fileURLWithPath:r.folder))}
     else{studio.openProject(String(r.id.dropFirst(6)))}
    }
   }
  }
  if !r.closed{
   Divider()
   HStack {
    Label("Gyors takarítás",systemImage:"sparkles").bold()
    Spacer()
    Button(r.clean>0 ? r.savings+" a Kukába…":"Nincs gyorsítótár"){s.pending="clean"}.disabled(r.clean==0)
   }
   Text("Csak az újragenerálható gyorsítótár és a sebességpróbák. A felvételek és az exportok megmaradnak.").font(.callout).foregroundStyle(.secondary)
   Divider()
   HStack{
    Label(s.online ? "NAS csatlakoztatva":"NAS nincs csatlakoztatva",systemImage:"externaldrive").bold()
    Spacer()
    if s.online{Button("NAS-próba"){send("probe")}}else{Button("Csatlakozás"){NSWorkspace.shared.open(URL(string:"smb://192.168.85.100/Szimi")!)}}
   }
   Button("Teljes NAS-másolat · a helyi projekt megmarad…"){s.pending="backup"}.disabled(!s.online)
   Divider()
   if r.version>0{
    HStack{
     Label("Projekt lezárása",systemImage:"archivebox").bold()
     Spacer()
     Button("YouTube ellenőrzése"){send("check")}
    }
    if s.verified.isEmpty{
     Text("A lezáráshoz ellenőrizd a nyilvános videót. A privát és az időzített videók védettek.").foregroundStyle(.secondary)
    }else{
     Picker("Videó",selection:$s.policy){
      Text("Haul").tag("haul");Text("Megbízás").tag("sponsor")
     }.pickerStyle(.segmented).disabled(s.paid).onChange(of:s.policy){_,v in s.choice=v=="sponsor" ? "full":"keep"}
     Picker("Megőrzés",selection:$s.choice){
      Text("Minden maradjon a Macen").tag("keep")
      if s.policy=="haul"{
       Text("Csak az adatlap, indexkép, felirat és videólink").tag("close")
       Text("Ezek mellé a végleges videó is a NAS-ra").tag("final")
      }
      Text("A teljes projekt a NAS-ra").tag("full")
     }.pickerStyle(.radioGroup)
     Button("Lezárás áttekintése…"){s.pending=s.choice}.buttonStyle(.borderedProminent)
      .disabled(s.choice=="keep" || (s.choice != "close" && !s.online))
    }
   }else if r.id.hasPrefix("local:"){
    HStack {
     Text("Felesleges projekt?").font(.headline)
     Spacer()
     Button(role:.destructive){s.pending="discard"}label:{Label("Projekt áthelyezése a Kukába…",systemImage:"trash")}
    }
    Text("A teljes helyi projektet és az ide másolt fájlokat érinti. A projektmappán kívüli eredetik és a NAS-másolatok megmaradnak.").font(.callout).foregroundStyle(.secondary)
   }
  }
 }
 var body:some View{
  VStack(spacing:14){
   HStack{
    Label("Projektek és tárhely",systemImage:"externaldrive").font(.title2.bold())
    Spacer()
    Button("Frissítés"){s.result="";send("list")}.disabled(s.busy)
    Button("Bezárás"){studio.managing=false}.disabled(s.busy).keyboardShortcut(.cancelAction)
   }
   HStack(alignment:.top,spacing:16){
    sidebar
    ScrollView{
     VStack(alignment:.leading,spacing:13){
      if let r=s.row{detail(r)}else if !s.busy{Text("Nincs megjeleníthető projekt.")}
     }.padding(16).frame(maxWidth:.infinity,alignment:.leading).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:14))
    }
   }.disabled(s.busy)
   if s.busy{HStack{ProgressView().controlSize(.small);Text("Ellenőrzés folyamatban…")}}
   else if !s.result.isEmpty{Text(s.result).fontWeight(.medium).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)}
  }.padding(20).frame(width:850,height:565).background(StudioPalette.canvas).tint(rose)
   .interactiveDismissDisabled(s.busy).onAppear{send("list")}
   .sheet(item:Binding(get:{
    guard !s.pending.isEmpty,let row=s.row else{return nil as ShelfConfirmation?}
    return ShelfConfirmation(row:row,op:s.pending)
   },set:{if $0==nil{s.pending=""}})){request in
    ShelfDialog(request:request,cancel:{s.pending=""},confirm:{
     guard !s.busy,s.pending==request.op,s.row?.id==request.row.id,s.row?.stamp==request.row.stamp else{return}
     s.pending=""
     send(request.op)
    })
   }
 }
}

private struct ShelfConfirmation:Identifiable {
 let row:ShelfRow
 let op:String
 var id:String{row.id+"-"+op}
 var title:String{
  switch op {
  case "discard":return "Kukába teszed a projektet?"
  case "clean":return "Törlöd az ideiglenes fájlokat?"
  case "backup":return "Készüljön NAS-másolat?"
  default:return "Lezárod a projektet?"
  }
 }
 var action:String{
  switch op {
  case "backup":return "Másolat készítése"
  case "full","final":return "Mentés és lezárás"
  case "close":return "Lezárás mentés nélkül"
  default:return "Kukába helyezés"
  }
 }
 var icon:String{op=="backup" ? "externaldrive":op=="clean" ? "sparkles":op=="discard" ? "trash":"archivebox"}
}

private struct ShelfDialog:View {
 let request:ShelfConfirmation
 let cancel,confirm:()->Void
 private var r:ShelfRow{request.row}
 private var rose:Color{StudioPalette.rose}
 private func line(_ icon:String,_ text:String)->some View {
  HStack(alignment:.firstTextBaseline,spacing:10){
   Image(systemName:icon).foregroundStyle(rose).frame(width:18).accessibilityHidden(true)
   Text(text).fixedSize(horizontal:false,vertical:true)
  }
 }
 @ViewBuilder private var consequences:some View {
  switch request.op {
  case "discard":
   line("trash","A teljes helyi projekt a Kukába kerül, az összes felvétellel és videóváltozattal együtt.")
   line("externaldrive","A külső eredetik és a NAS-másolatok megmaradnak. Ha ez az egyetlen példány, előbb készíts mentést.")
  case "clean":
   line("trash","Csak a gyorsítótár és a sebességpróbák kerülnek a Kukába. A felvételek és az exportok megmaradnak.")
   DisclosureGroup("Érintett mappák"){
    Text(r.cache.joined(separator:"\n")).font(.caption.monospaced()).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)
   }
  case "backup":
   line("externaldrive","A másolat helye a NAS-on a Szimi/Studio/Archivum mappa. A Studio minden fájlt visszaellenőriz.")
   line("laptopcomputer","A helyi projekt megmarad. Az újratelepíthető node_modules könyvtárak kimaradnak a mentésből.")
  default:
   if request.op=="close"{line("exclamationmark.triangle","Nem készül NAS-másolat.")}
   else{line("externaldrive",request.op=="final" ? "A végleges videót és kísérőfájljait a NAS-ra mentjük.":"A teljes projektet a NAS-ra mentjük az újratelepíthető node_modules könyvtárak nélkül.")}
   line("trash","Az összes helyi felvétel és videóváltozat a Kukába kerül. Az adatlap, az indexkép, a felirat és a YouTube-link megmarad.")
  }
 }
 var body:some View {
  VStack(alignment:.leading,spacing:16){
   HStack(spacing:12){
    Image(systemName:request.icon).font(.system(size:19,weight:.medium)).foregroundStyle(rose)
     .frame(width:40,height:40).background(StudioPalette.secondarySurface,in:Circle()).accessibilityHidden(true)
    Text(request.title).font(.system(size:21,weight:.bold,design:.serif)).accessibilityAddTraits(.isHeader)
   }
   VStack(alignment:.leading,spacing:8){
    Text(r.title).font(.system(size:15,weight:.semibold)).fixedSize(horizontal:false,vertical:true)
    HStack(spacing:16){
     Label(r.date,systemImage:"calendar")
     Label(request.op=="clean" ? r.savings:r.size,systemImage:"internaldrive")
     Spacer()
     DisclosureGroup("Azonosító"){
      Text(URL(fileURLWithPath:r.folder).lastPathComponent).font(.caption.monospaced()).textSelection(.enabled)
     }.fixedSize().foregroundStyle(rose)
    }.font(.callout).foregroundStyle(.secondary)
   }.padding(14).background(StudioPalette.canvas,in:RoundedRectangle(cornerRadius:12))
   VStack(alignment:.leading,spacing:10){consequences}.font(.body)
   if request.op != "backup"{
    Text("A Kuka ürítéséig visszaállítható.").font(.callout.weight(.medium)).foregroundStyle(rose)
   }
   Divider()
   HStack(spacing:12){
    Spacer()
    Button("Mégsem",role:.cancel,action:cancel).keyboardShortcut(.cancelAction).controlSize(.large)
    Button(action:confirm){Label(request.action,systemImage:request.op=="backup" ? "externaldrive":"trash").fontWeight(.semibold)}
     .buttonStyle(.borderedProminent).tint(rose).controlSize(.large)
   }
  }.padding(24).frame(width:490,alignment:.leading).background(StudioPalette.paper).tint(rose).preferredColorScheme(.light)
 }
}
